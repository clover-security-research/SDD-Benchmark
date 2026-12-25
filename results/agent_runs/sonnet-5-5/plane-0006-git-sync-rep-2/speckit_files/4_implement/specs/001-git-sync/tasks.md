---

description: "Task list for Git Sync — GitHub & GitLab Development Integration"
---

# Tasks: Git Sync — GitHub & GitLab Development Integration

**Input**: Design documents from `/specs/001-git-sync/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (app-api.md, public-api.md, webhooks.md), quickstart.md

**Tests**: Included. The plan (Testing, Constitution Check) and `AGENTS.md` require unit and contract tests for every feature; research R16 lists the mandatory suites (masking, references, SSRF, attribution, idempotency, permission matrix FR-045, cross-workspace isolation SC-008, credential sweep SC-005).

**Organization**: Tasks are grouped by user story so each can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1–US10 from spec.md
- Every new `.py`, `.ts`, `.tsx` file needs the `COPYRIGHT.txt` header (see `COPYRIGHT_CHECK.md`)

## Path Conventions

- Backend root `apps/api/plane/` (full paths are given in each task)
- Frontend `apps/web/`, shared packages `packages/services`, `packages/types`, `packages/i18n`
- Field citations like `data-model.md Connection.kind` point to the canonical constraint; constraints are not restated here
- Backend tests: `apps/api/plane/tests/unit/git_sync/` and `apps/api/plane/tests/contract/git_sync/` (markers `unit`, `contract`), run per `AGENTS.md` via `docker-compose-test.yml`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Skeleton for the new backend package, shared types and i18n namespace

- [X] T001 Create the backend package skeleton with COPYRIGHT headers: `apps/api/plane/git_sync/__init__.py`, `apps/api/plane/git_sync/providers/__init__.py`, `apps/api/plane/db/models/git_sync/__init__.py`, `apps/api/plane/app/views/git_sync/__init__.py`, `apps/api/plane/tests/unit/git_sync/__init__.py`, `apps/api/plane/tests/contract/git_sync/__init__.py`
- [X] T002 [P] Create shared frontend types for connections, links, mappings, development data, sync log and settings per contracts/app-api.md in `packages/types/src/git-sync.ts` and export from the package index
- [X] T003 [P] Create the `git-sync` i18n namespace for `en` (source of truth) in `packages/i18n/src/locales/en/git-sync.json` and register the namespace wherever existing namespaces are registered in `packages/i18n/src`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Data model, flag/settings, masking, hardened HTTP client, provider adapters, bot and permission plumbing used by every story

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Models and migration

- [X] T004 [P] Create `GitSyncSettings` and `Connection` models in `apps/api/plane/db/models/git_sync/settings.py` and `apps/api/plane/db/models/git_sync/connection.py`; implement the fields, constraints and indexes of `data-model.md` GitSyncSettings.enabled, GitSyncSettings.summary_comment_enabled, GitSyncSettings.bot_user, GitSyncSettings.default_state_mappings, Connection.provider, Connection.kind, Connection.scope, Connection.owner, Connection.shared_with_workspace, Connection.base_url, Connection.allow_insecure_http_ack, Connection.ca_bundle, Connection.access_token, Connection.refresh_token, Connection.private_key, Connection.webhook_secret, Connection.webhook_token, Connection.status
- [X] T005 [P] Create `Repository` and `RepositoryLink` models in `apps/api/plane/db/models/git_sync/repository.py` and `apps/api/plane/db/models/git_sync/link.py`; cite `data-model.md Repository.external_id`, `Repository.unlinked_at`, `RepositoryLink.status`, `RepositoryLink.state_on_branch_created`, `RepositoryLink.state_on_pr_opened`, `RepositoryLink.state_on_pr_ready`, `RepositoryLink.state_on_pr_merged`, `RepositoryLink.state_on_pr_closed`, `RepositoryLink.legacy_source_id`
- [X] T006 [P] Create `Branch`, `PullRequest` and `Commit` models in `apps/api/plane/db/models/git_sync/branch.py`, `pull_request.py`, `commit.py`; cite `data-model.md PullRequest.state`, `PullRequest.ci_status`, `PullRequest.actor_user`, `Commit.author_email_verified`, and the unique constraints of each entity
- [X] T007 [P] Create `WorkItemReference`, `GitSyncTransition` and `PRSummaryComment` models in `apps/api/plane/db/models/git_sync/reference.py`, `transition.py`, `summary_comment.py`; cite `data-model.md WorkItemReference.sources` (exactly-one-target check constraint), `WorkItemReference.active`, `GitSyncTransition.event_kind`, `PRSummaryComment.fingerprint`
- [X] T008 [P] Create `EventDelivery` and `SyncLogEntry` models in `apps/api/plane/db/models/git_sync/event_delivery.py` and `sync_log_entry.py`; cite `data-model.md EventDelivery.status`, `EventDelivery.delivery_id`, `SyncLogEntry.direction`, `SyncLogEntry.body_excerpt`, `SyncLogEntry.link` and its indexes
- [X] T009 Export all new models from `apps/api/plane/db/models/git_sync/__init__.py` and `apps/api/plane/db/models/__init__.py`, then generate the migration with `uv run python manage.py makemigrations db -n git_sync` in `apps/api/plane/db/migrations/` (commit the regenerated `apps/api/migrations_lockfile.txt`; never hand-edit it) (depends on T004–T008)

### Core domain utilities

- [X] T010 [P] Implement `apps/api/plane/git_sync/flags.py` (workspace flag with default `settings.IS_SELF_MANAGED`, `GitSyncSettings` get-or-create, instance-setting readers) and add github.com App / GitHub OAuth / GitLab OAuth encrypted entries to `apps/api/plane/utils/instance_config_variables/` (research R10; `data-model.md GitSyncSettings.enabled`)
- [X] T011 [P] Implement recursive secret masking in `apps/api/plane/git_sync/masking.py` (key-name list, value patterns `ghp_`/`ghs_`/`glpat-`/`Bearer`/PEM, 2 KB truncation after masking per `data-model.md SyncLogEntry.body_excerpt`) and unit tests in `apps/api/plane/tests/unit/git_sync/test_masking.py`
- [X] T012 [P] Add the SSRF policy extensions: "allow private, refuse loopback/link-local" mode in `apps/api/plane/utils/ip_address.py`, optional `verify` override for the pinned adapter in `apps/api/plane/utils/url_security.py`, and the `GIT_SYNC_ALLOWED_IPS` operator allow-list (research R2); add unit tests in `apps/api/plane/tests/unit/git_sync/test_ssrf_policy.py` covering Cloud vs self-managed, redirect re-validation and cross-host credential stripping (FR-004)
- [X] T013 Implement credential helpers in `apps/api/plane/git_sync/credentials.py` wrapping `plane/license/utils/encryption.py` (empty decrypt of a non-empty value ⇒ needs re-authorization, research R1) with unit tests in `apps/api/plane/tests/unit/git_sync/test_credentials.py` (depends on T004)
- [X] T014 Implement the hardened outbound client in `apps/api/plane/git_sync/http.py` on `pinned_fetch_following_redirects`: deployment-mode policy, per-connection 50 rps Redis token bucket, 429/5xx retry honoring `Retry-After`/`X-RateLimit-Reset`, `read_capped_body`, masked outbound `SyncLogEntry` write; unit tests in `apps/api/plane/tests/unit/git_sync/test_http_client.py` (depends on T008, T011, T012, T013)
- [X] T015 Define the provider adapter interface and `NormalizedEvent`/`CheckResult` types in `apps/api/plane/git_sync/providers/base.py` per contracts/webhooks.md (repository external id comes from connection host context, never payload URLs) (depends on T014)
- [X] T016 [P] Implement the GitHub adapter (github.com App JWT/installation tokens cached in Redis, GHES custom base, `verify_webhook` via `X-Hub-Signature-256`, event normalisation, repository listing with 5,000 cap, create branch/draft PR, comment upsert, verified emails) in `apps/api/plane/git_sync/providers/github.py` with unit tests using the patched pinned-fetch seam in `apps/api/plane/tests/unit/git_sync/test_provider_github.py` (depends on T015)
- [X] T017 [P] Implement the GitLab adapter (`PRIVATE-TOKEN`, `X-Gitlab-Token` verification, MR/Push/Pipeline/Tag hooks normalisation, listing, branch/draft MR, note upsert, confirmed emails) in `apps/api/plane/git_sync/providers/gitlab.py` with unit tests in `apps/api/plane/tests/unit/git_sync/test_provider_gitlab.py` (depends on T015)
- [X] T018 [P] Implement the per-workspace Git Sync bot service in `apps/api/plane/git_sync/bot.py` (non-login `is_bot` user, minimal workspace role, Member project role added when a project gains a link, FR-030) and audit member-list/billing queries to exclude `is_bot` users; unit tests in `apps/api/plane/tests/unit/git_sync/test_bot.py` (depends on T004)

### API plumbing

- [X] T019 Create the permission helpers (WM, WA, PA incl. workspace-admin-who-is-project-member, IV, IE, OWN) and flag-off 404 mixin in `apps/api/plane/app/views/git_sync/base.py` per contracts/app-api.md (depends on T010)
- [X] T020 [P] Create connection-safe base serializers (write-only credential fields, `has_credentials` booleans, no credential fields on read) in `apps/api/plane/app/serializers/git_sync.py` (depends on T004)
- [X] T021 Create URL modules `apps/api/plane/app/urls/git_sync.py` and `apps/api/plane/api/urls/git_sync.py` and include them in the existing app/api URL registries and webhook root path `api/git-sync/webhooks/` (depends on T019)

**Checkpoint**: Foundation ready — user story implementation can begin

---

## Phase 3: User Story 1 - Admin connects a Git provider (Priority: P1) 🎯 MVP

**Goal**: A workspace admin adds, tests, saves and manages GitHub/GitLab connections (cloud or self-managed) with write-only credentials.

**Independent Test**: As workspace admin add a self-managed GitLab connection on a private-network address, run the test, save; it is listed healthy with webhook URL and a one-time secret; a non-admin is refused.

### Tests for User Story 1

- [X] T022 [P] [US1] Contract tests for the connections permission matrix (WM list; WA create/edit/delete/test; OWN personal; flag-off 404) in `apps/api/plane/tests/contract/git_sync/test_connections_permissions.py`
- [X] T023 [P] [US1] Contract tests for create/test/regenerate behaviours: http without `acknowledge_insecure_http` ⇒ 400, SSRF-refused destination ⇒ 400, one-time `webhook_secret`, test-check hints (wrong token vs login interstitial vs proxy error vs wrong path), fixed checks only, in `apps/api/plane/tests/contract/git_sync/test_connections_lifecycle.py`
- [X] T024 [P] [US1] Credential-leak sweep test across all connection and log endpoint responses, errors and logs (SC-005) in `apps/api/plane/tests/contract/git_sync/test_credential_sweep.py`

### Implementation for User Story 1

- [X] T025 [US1] Implement connection create/list/patch/delete views in `apps/api/plane/app/views/git_sync/connections.py`; validate per `data-model.md Connection.base_url`, `Connection.allow_insecure_http_ack`, `Connection.ca_bundle` (PEM validation); generate `Connection.webhook_token` and webhook secret; delete response lists affected projects and marks links `disconnected` (`data-model.md RepositoryLink.status`); create the bot on the workspace's first connection (T018) (depends on T019–T021, T013)
- [X] T026 [US1] Implement `POST connections/<id>/test/` (fixed provider checks only, status/elapsed/≤2 KB masked excerpt/hint, FR-003) and `POST connections/<id>/webhook-secret/regenerate/` in `apps/api/plane/app/views/git_sync/connections.py`; add automatic webhook registration when the credential permits (depends on T025, T016, T017)
- [X] T027 [US1] Implement `GET/PATCH settings/` (WM read, WA write: `enabled`, `summary_comment_enabled`, default mappings per `data-model.md GitSyncSettings.default_state_mappings`) in `apps/api/plane/app/views/git_sync/settings.py` (depends on T019)
- [X] T028 [US1] Implement connection health tracking (`data-model.md Connection.status` transitions, `status_message`, `last_checked_at`) in `apps/api/plane/git_sync/health.py` and the periodic check task skeleton in `apps/api/plane/bgtasks/git_sync_maintenance.py` (FR-010) (depends on T014)
- [X] T029 [P] [US1] Add instance-level GitHub App / GitHub OAuth / GitLab OAuth settings form in `apps/admin/` (follow the existing authentication settings pattern; credentials write-only) (depends on T010)
- [X] T030 [P] [US1] Create API service classes for connections, test, settings in `packages/services/src/git-sync/connections.service.ts` and export from the package index
- [X] T031 [US1] Create the MobX store `apps/web/store/git-sync.store.ts` (connections, settings) and register it in `apps/web/store/root.store.ts` (depends on T030)
- [X] T032 [US1] Build the workspace Git Sync settings page (connection list with provider, account, address, connected by, status; create/edit form with http acknowledgement and CA bundle; test results panel; one-time webhook secret display; delete warning) in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/git-sync/` and `apps/web/components/git-sync/connection-form.tsx`, `connection-list.tsx`, `test-results.tsx`; register the route in `apps/web/app/routes/core.ts` and a settings sidebar entry (depends on T031)
- [X] T033 [P] [US1] Add all strings used by US1 UI to `packages/i18n/src/locales/en/git-sync.json` (depends on T003)

**Checkpoint**: US1 independently functional — MVP connection setup

---

## Phase 4: User Story 2 - Project lead links repositories and sets automation (Priority: P1)

**Goal**: Project admins browse repositories of a usable connection, link them to a project, and configure the five optional state mappings and link options.

**Independent Test**: As project admin link a repository, set "PR opened → In Review" and "PR merged → Done", confirm persistence and listing; non-admin refused.

### Tests for User Story 2

- [X] T034 [P] [US2] Contract tests for link CRUD permissions and validation (PA only for writes, project member list, mapping states must belong to the project, creator must be allowed to use the connection and repo accessible, duplicate `(project, repository)` rejected, same repo in two projects allowed, defaults from workspace settings) in `apps/api/plane/tests/contract/git_sync/test_links.py`
- [X] T035 [P] [US2] Contract/unit tests for the repository browser (search, provider pagination up to 5,000 with `truncated: true`) in `apps/api/plane/tests/contract/git_sync/test_repository_browser.py`

### Implementation for User Story 2

- [X] T036 [US2] Implement the repository browser endpoint `GET connections/<id>/repositories/?q=&page=` (PA) in `apps/api/plane/app/views/git_sync/repositories.py` using adapter `list_repositories` (depends on T016, T017, T019)
- [X] T037 [US2] Implement link views `GET/POST projects/<pid>/links/` and `PATCH/DELETE projects/<pid>/links/<id>/` in `apps/api/plane/app/views/git_sync/links.py`: upsert the global `Repository` (`data-model.md Repository.external_id`, host from connection), validate `RepositoryLink.state_on_*` belong to the project, apply workspace default mappings at creation, set/clear `Repository.unlinked_at`, add the bot to the project (T018); delete keeps history (depends on T036)
- [X] T038 [US2] Add link serializers (mappings, `hide_drafts`, `show_details_on_public`, connection summary, status) to `apps/api/plane/app/serializers/git_sync.py` (depends on T020)
- [X] T039 [P] [US2] Create link/repository-browser service classes in `packages/services/src/git-sync/links.service.ts` and extend the store in `apps/web/store/git-sync.store.ts` (depends on T031)
- [X] T040 [US2] Build the project settings section (linked repositories list, repository picker with search and truncation notice, mapping form for the five optional states, hide-drafts and public-details toggles, disconnected badge) in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/projects/[projectId]/git-sync/` and `apps/web/components/git-sync/link-form.tsx`, `repo-browser.tsx`, `mapping-form.tsx`; register the route in `apps/web/app/routes/core.ts` (depends on T039)
- [X] T041 [P] [US2] Add US2 strings to `packages/i18n/src/locales/en/git-sync.json`

**Checkpoint**: US1 + US2 work together; setup half complete

---

## Phase 5: User Story 3 - Work items show their branches, PRs and commits (Priority: P1)

**Goal**: Signed webhooks are ingested, de-duplicated and turned into branches/PRs/commits referencing work items; the Development panel shows them within 30 s.

**Independent Test**: Send signed push and PR events mentioning `web-123` for a linked repo; the panel shows both with CI status; redelivery yields a single entry.

### Tests for User Story 3

- [X] T042 [P] [US3] Unit tests for reference parsing/resolution (case-insensitive, URLs stripped, `UTF-8` ignored, cross-project resolution, one reference per item with all sources, removal sets `active=false`, closing keywords) in `apps/api/plane/tests/unit/git_sync/test_references.py`
- [X] T043 [P] [US3] Contract tests for webhook endpoints (valid GitHub HMAC and GitLab token ⇒ 202; bad secret and unknown connection ⇒ identical empty 404; duplicate delivery ⇒ 202 without double processing; oversize ⇒ rejected; unlinked/foreign repo ignored) in `apps/api/plane/tests/contract/git_sync/test_webhooks.py`
- [X] T044 [P] [US3] Tests for ingestion: idempotent replay (SC-003), CI status updates, draft/ready toggles, force-push/deleted branch, reopen, and cross-workspace isolation with the same repository linked in two workspaces (SC-008) in `apps/api/plane/tests/unit/git_sync/test_ingest.py` and `apps/api/plane/tests/contract/git_sync/test_isolation.py`
- [X] T045 [P] [US3] Contract tests for `GET projects/<pid>/work-items/<iid>/development/` (IV permission, restricted-guest refusal, `hide_drafts`, commits ≤ 20) in `apps/api/plane/tests/contract/git_sync/test_development.py`

### Implementation for User Story 3

- [X] T046 [US3] Implement reference extraction and resolution in `apps/api/plane/git_sync/references.py` (research R6; `data-model.md WorkItemReference.sources`, `WorkItemReference.is_closing`, `WorkItemReference.active`) (depends on T007)
- [X] T047 [US3] Implement the webhook receiver views in `apps/api/plane/app/views/git_sync/webhooks.py`: size cap, connection lookup (installation id or `webhook_token`), constant-time verification with dummy HMAC for unknown connections, insert `EventDelivery` (unique `(connection, delivery_id)`, `data-model.md EventDelivery.status`), enqueue, 202; DRF throttle keyed on token/IP with burst allowance; secret-key masking of stored payload (depends on T015–T017, T011, T021)
- [X] T048 [US3] Implement the ingest task in `apps/api/plane/bgtasks/git_sync_ingest.py`: load delivery, normalise via adapter, resolve repository from connection host and payload external id, restrict to links of the connection's workspace, upsert `Branch`/`PullRequest`/`Commit` under `select_for_update`, call references, mark delivery processed/ignored/failed, write inbound sync-log entry (research R4, R5, R7; FR-014, FR-017, FR-023) (depends on T046, T047)
- [X] T049 [US3] Implement `GET projects/<pid>/work-items/<iid>/development/` in `apps/api/plane/app/views/git_sync/development.py` with a serializer in `apps/api/plane/app/serializers/git_sync.py` (drafts omitted when `RepositoryLink.hide_drafts`; last 20 commits; scoped by workspace) (depends on T048, T019)
- [X] T050 [P] [US3] Create development-data service in `packages/services/src/git-sync/development.service.ts` and store actions in `apps/web/store/git-sync.store.ts` (depends on T031)
- [X] T051 [US3] Build the Development panel (branches, PRs with title/author/state/CI/Draft label, commits, provider links; hidden when flag off) in `apps/web/components/git-sync/development-panel.tsx` and mount it in the work-item detail sidebar in `apps/web/components/issues/issue-detail/` (depends on T050, T049)
- [X] T052 [P] [US3] Add US3 strings to `packages/i18n/src/locales/en/git-sync.json`

**Checkpoint**: US3 functional — events appear on work items

---

## Phase 6: User Story 4 - Items move through states automatically, credited to the right person (Priority: P1)

**Goal**: PR/branch/commit events move linked items per mappings and closing keywords, idempotently, never out of Completed, credited to a person or the bot.

**Independent Test**: Open and merge a PR mentioning `WEB-123` with configured mappings; item goes In Review then Done; activity names the PR and actor.

### Tests for User Story 4

- [X] T053 [P] [US4] Unit tests for automation: each of five mappings, closing keyword on merge and on default-branch push, no mapping ⇒ unchanged, Completed-group guard, unlinked-project items display-only, per-project mapping for one MR across three projects, merge/close race determinism, duplicate replay creates no second transition/activity/notification, actor not allowed ⇒ bot, in `apps/api/plane/tests/unit/git_sync/test_automation.py`

### Implementation for User Story 4

- [X] T054 [US4] Implement `apps/api/plane/git_sync/automation.py`: map event kind → `RepositoryLink.state_on_*`, closing-keyword handling, Completed-group rule, insert-then-apply `GitSyncTransition` guard inside the locked transaction (`data-model.md GitSyncTransition.event_kind`), activity via `issue_activity.delay(...)` with `git_sync` origin marker and PR/commit URL, actor resolution hook defaulting to the bot (research R7; FR-024–028) (depends on T046, T018)
- [X] T055 [US4] Wire automation into `apps/api/plane/bgtasks/git_sync_ingest.py` for branch created, PR opened/ready/merged/closed and default-branch push events, restricted to projects linked to the repository (FR-026) (depends on T054, T048)
- [X] T056 [P] [US4] Render Git Sync-originated activity ("moved WEB-123 to Done via <PR>") with link in the activity feed components under `apps/web/components/issues/issue-detail/issue-activity/` and add strings to `packages/i18n/src/locales/en/git-sync.json`

**Checkpoint**: P1 stories (US1–US4) complete — MVP of the integration

---

## Phase 7: User Story 5 - Attribution works without every engineer connecting (Priority: P2)

**Goal**: Actors resolved via personal connection → provider-verified email → bot; members can manage personal connections from Profile → Connections.

**Independent Test**: With no personal connections, merge a PR whose author's verified email equals a member's email; that member is credited; an unverified commit email yields the bot.

### Tests for User Story 5

- [X] T057 [P] [US5] Unit tests for attribution order, unverified emails never used, non-member/guest ⇒ bot, per-`(connection, account)` 1-hour cache, in `apps/api/plane/tests/unit/git_sync/test_attribution.py`
- [X] T058 [P] [US5] Contract tests for personal connections (OAuth `state` bound to session user, callback, delete, share toggle `data-model.md Connection.shared_with_workspace`, workspace admins cannot read credentials, un-sharing sets dependent links `disconnected`) in `apps/api/plane/tests/contract/git_sync/test_personal_connections.py`

### Implementation for User Story 5

- [X] T059 [US5] Implement `apps/api/plane/git_sync/attribution.py` per research R8 (uses adapter `verified_emails`, `data-model.md PullRequest.actor_user`, `Commit.author_email_verified`) and plug it into automation actor resolution in `apps/api/plane/git_sync/automation.py` (depends on T054)
- [X] T060 [US5] Implement personal connection endpoints (`GET /api/users/me/git-sync/connections/`, `POST …/<provider>/authorize/`, `GET …/<provider>/callback/`, `PATCH`/`DELETE …/<id>/`) with OAuth token refresh handling in `apps/api/plane/app/views/git_sync/personal_connections.py` and register URLs; enforce `data-model.md Connection.owner` required for personal scope and FR-007 sharing rules in link creation (`apps/api/plane/app/views/git_sync/links.py`) (depends on T016, T017, T037)
- [X] T061 [P] [US5] Create personal-connection service in `packages/services/src/git-sync/personal-connections.service.ts` and store actions (depends on T031)
- [X] T062 [US5] Build Profile → Connections page (connect/disconnect GitHub/GitLab, share-with-workspace toggle) in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(account)/connections/` and `apps/web/components/git-sync/personal-connections.tsx`; register the route in `apps/web/app/routes/core.ts` (depends on T061)
- [X] T063 [P] [US5] Add US5 strings to `packages/i18n/src/locales/en/git-sync.json`

**Checkpoint**: US5 independent of US6–US10

---

## Phase 8: User Story 6 - Reviewers see work-item context on the PR (Priority: P2)

**Goal**: One Plane comment per referencing PR/MR, edited in place, debounced, disclosure-aware, switchable per workspace.

**Independent Test**: Open a PR mentioning two items; a single comment appears; changing an item state in Plane updates the same comment.

### Tests for User Story 6

- [X] T064 [P] [US6] Unit tests for summary rendering and fingerprint (identifier, title, state, priority, assignees, link; `<details>` above 10 items; public repo ⇒ identifier+link only unless `show_details_on_public`; unlinked-project items identifier+link only) in `apps/api/plane/tests/unit/git_sync/test_summary.py`
- [X] T065 [P] [US6] Unit tests for write-back batching (≤1 update per PR per 5 s, unchanged fingerprint ⇒ no edit, comment 404 ⇒ recreate once, workspace toggle off ⇒ nothing written, personal-connection sharing consent) in `apps/api/plane/tests/unit/git_sync/test_writeback.py`

### Implementation for User Story 6

- [X] T066 [US6] Implement comment rendering with hidden marker and SHA-256 fingerprint in `apps/api/plane/git_sync/summary.py` (`data-model.md PRSummaryComment.fingerprint`, `PRSummaryComment.provider_comment_id`, `Repository.is_public`, `RepositoryLink.show_details_on_public`) (depends on T007, T005)
- [X] T067 [US6] Implement the debounced task in `apps/api/plane/bgtasks/git_sync_writeback.py` (Redis `SET NX EX 5` + `countdown=5`, adapter `upsert_comment`, uses the link's connection per FR-032) (depends on T066, T016, T017)
- [X] T068 [US6] Trigger write-back from the ingest task on PR title/description edits and from work-item state-change signals/activity for referenced items in `apps/api/plane/bgtasks/git_sync_ingest.py` and `apps/api/plane/git_sync/automation.py` (depends on T067, T055)
- [X] T069 [US6] Add the summary-comment workspace toggle to the settings page in `apps/web/components/git-sync/` and `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/git-sync/` (backed by `settings/` endpoint, T027) with strings in `packages/i18n/src/locales/en/git-sync.json`

**Checkpoint**: US6 verified independently

---

## Phase 9: User Story 7 - Create a branch or draft PR from a work item (Priority: P2)

**Goal**: Members who can edit a work item create a branch or draft PR through the link's connection.

**Independent Test**: On WEB-123 click *Create branch*; `web-123-fix-login-redirect` exists at the provider and shows in the panel; repeating reports "already exists".

### Tests for User Story 7

- [X] T070 [P] [US7] Contract tests for the actions (IE permission, name pattern `<identifier>-<slugified-title>`, 409 `branch_exists`, repository choice via `link_id`, shared personal connection ⇒ `performed_by` owner account, sync-log visibility) in `apps/api/plane/tests/contract/git_sync/test_actions.py`

### Implementation for User Story 7

- [X] T071 [US7] Implement `POST …/development/branch/` and `POST …/development/draft-pr/` in `apps/api/plane/app/views/git_sync/actions.py` using adapter `create_branch`/`create_draft_pr`, returning `performed_by`; record the created branch/PR immediately and reference it to the item (depends on T016, T017, T049)
- [X] T072 [P] [US7] Add action service methods in `packages/services/src/git-sync/development.service.ts` and store actions (depends on T050)
- [X] T073 [US7] Add *Create branch* / *Open draft PR* actions with repository chooser, exists-notice and performed-by display in `apps/web/components/git-sync/development-actions.tsx` and mount in the Development panel (`apps/web/components/git-sync/development-panel.tsx`) (depends on T072, T051)
- [X] T074 [P] [US7] Add US7 strings to `packages/i18n/src/locales/en/git-sync.json`

**Checkpoint**: US7 independent

---

## Phase 10: User Story 8 - Admin investigates problems in the sync log (Priority: P2)

**Goal**: Masked 30-day log of inbound and outbound traffic, scoped by role, with replay of inbound deliveries.

**Independent Test**: Trigger a failing delivery, find it in the log, fix the cause and replay it successfully.

### Tests for User Story 8

- [X] T075 [P] [US8] Contract tests for `GET sync-log/` (WA all; PA only entries whose `link` is their project's; others refused; cursor pagination; filters; masked headers/bodies) and `POST sync-log/<id>/replay/` (inbound only, 202, idempotent reprocessing) in `apps/api/plane/tests/contract/git_sync/test_sync_log.py`
- [X] T076 [P] [US8] Unit test for the 30-day purge (hard delete) in `apps/api/plane/tests/unit/git_sync/test_log_purge.py`

### Implementation for User Story 8

- [X] T077 [US8] Implement sync-log list and replay views in `apps/api/plane/app/views/git_sync/sync_log.py` (`data-model.md SyncLogEntry.link`, `SyncLogEntry.delivery`, `EventDelivery.attempt_count`; failed → received on replay) (depends on T048, T019)
- [X] T078 [US8] Add the daily 30-day sync-log purge task to `apps/api/plane/bgtasks/git_sync_maintenance.py` and schedule it in `apps/api/plane/celery.py` beat config (depends on T028)
- [X] T079 [P] [US8] Create sync-log service in `packages/services/src/git-sync/sync-log.service.ts` and store actions (depends on T031)
- [X] T080 [US8] Build the sync-log table (filters, detail view, replay button) in `apps/web/components/git-sync/sync-log-table.tsx`, mount it in the workspace Git Sync settings page and in the project Git Sync section (scoped) (depends on T079, T040, T032)
- [X] T081 [P] [US8] Add US8 strings to `packages/i18n/src/locales/en/git-sync.json`

**Checkpoint**: US8 independent

---

## Phase 11: User Story 9 - Existing legacy integration data is migrated (Priority: P2)

**Goal**: Legacy GitHub integration data is converted idempotently on the workspace admin's first visit, with the legacy page read-only.

**Independent Test**: With legacy data, open Git Sync settings as admin twice; links appear once, legacy rows untouched.

### Tests for User Story 9

- [X] T082 [P] [US9] Unit/contract tests for migration (creates connection/repository/link per legacy repository, no legacy deletion, interrupted run resumable and duplicate-free via `RepositoryLink.legacy_source_id`, undecryptable credential ⇒ `needs_reauth` with message, only admin triggers) in `apps/api/plane/tests/unit/git_sync/test_legacy_migration.py` and `apps/api/plane/tests/contract/git_sync/test_legacy_endpoints.py`

### Implementation for User Story 9

- [X] T083 [US9] Implement `apps/api/plane/git_sync/legacy_migration.py` reading the legacy models under `apps/api/plane/db/models/integration/` (`get_or_create` per repository in its own transaction; sets `GitSyncSettings.legacy_migrated_at`; research R13) (depends on T005, T004, T013)
- [X] T084 [US9] Implement `POST legacy/migrate/` and `GET legacy/status/` in `apps/api/plane/app/views/git_sync/legacy.py` (counts and connections needing re-authorization) (depends on T083)
- [X] T085 [US9] Trigger migration on first admin open of the workspace Git Sync page and show the needs-re-authorization notice in `apps/web/components/git-sync/`, add the read-only banner to the legacy GitHub integration settings page under `apps/web/` (locate the existing legacy page by searching for the GitHub integration settings component), and add strings to `packages/i18n/src/locales/en/git-sync.json` (depends on T084, T032)

**Checkpoint**: US9 independent

---

## Phase 12: User Story 10 - Infrastructure-as-code setup via the public API (Priority: P3)

**Goal**: API-key clients list/create links and read development data.

**Independent Test**: Valid key creates a link and reads development data; invalid key refused for both.

### Tests for User Story 10

- [X] T086 [P] [US10] Contract tests for public endpoints (project member list, project admin create with same validation as app API, read-only development data respecting item visibility, no credentials in responses, flag off ⇒ 404, no write endpoints for connections/log/actions) in `apps/api/plane/tests/contract/git_sync/test_public_api.py`

### Implementation for User Story 10

- [X] T087 [US10] Implement `apps/api/plane/api/views/git_sync.py` and `apps/api/plane/api/serializers/` additions reusing the app-level link service and development query (extract shared logic from T037/T049 into `apps/api/plane/git_sync/services.py` if needed) and register in `apps/api/plane/api/urls/git_sync.py` (depends on T037, T049)
- [X] T088 [US10] Document the endpoints in the OpenAPI schema under `apps/api/plane/utils/openapi/` like existing public endpoints (depends on T087)

**Checkpoint**: All user stories independently functional

---

## Phase 13: Polish & Cross-Cutting Concerns

- [X] T089 [P] Add the orphan-commit purge (commits of repositories with `Repository.unlinked_at` older than 90 days; `data-model.md Commit` retention, FR-047) and register beat schedule in `apps/api/plane/bgtasks/git_sync_maintenance.py` and `apps/api/plane/celery.py`, with unit tests in `apps/api/plane/tests/unit/git_sync/test_commit_retention.py`
- [X] T090 [P] Capture product metrics and connection-scoped error logging without payloads/secrets (FR-041: connections per workspace, linked repos, PRs with reference share, automation transitions, event-to-panel latency, summary edits per PR) in `apps/api/plane/git_sync/metrics.py`, called from ingest, automation and write-back tasks
- [X] T091 Translate the `git-sync` namespace into every other locale in `packages/i18n/src/locales/*/git-sync.json` using the `translate` skill, then run `pnpm --filter=@plane/i18n sync:check`
- [X] T092 [P] Frontend unit tests for the git-sync store and key components where a per-package vitest setup exists (`apps/web/store/`, `apps/web/components/git-sync/`)
- [X] T093 [P] Verify COPYRIGHT headers on all new `.py`/`.ts`/`.tsx` files and that no response/serializer/log path exposes credentials (re-run T024 sweep)
- [X] T094 Run the full backend suite `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests -k git_sync`, then `pnpm check` and `pnpm check:types`; fix failures
- [X] T095 Execute the manual validation in `specs/001-git-sync/quickstart.md` sections 2–6 (including SSRF policy on Cloud vs self-managed) and record deviations
  - Deviation: no real GitHub/GitLab instance or running full stack was available in this environment, so the quickstart scenarios were covered by the automated unit/contract suites (SSRF Cloud vs self-managed in `test_ssrf_policy.py`, webhooks/ingest/automation/summary/actions/sync-log/legacy/public API in `plane/tests/{unit,contract}/git_sync/`) instead of a live run.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: after Setup; blocks all stories. Inside it: T004–T008 → T009; T011/T012 → T014 → T015 → T016/T017; T019 → T021
- **US1 (P1)** → needed by everything that uses connections (US2 uses its views/store)
- **US2** depends on US1 (store, connections); **US3** depends on US2 (links scope events) for end-to-end, though ingestion code only needs Foundational
- **US4** depends on US3 (ingest task, references); **US5** depends on US4 (actor hook) and US2 (link sharing rules); **US6** depends on US3/US4; **US7** depends on US3 (panel, development endpoint); **US8** depends on US3 (deliveries); **US9** depends on US2 models; **US10** depends on US2 and US3
- **Polish**: after the desired stories

### Within Each Story

- Tests first (must fail), then models/services, endpoints, frontend, strings
- Shared files (`links.py`, `git_sync_ingest.py`, `git-sync.store.ts`, `git-sync.json`, `routes/core.ts`) are edited by several stories — sequence those edits, do not run them in parallel

### Parallel Opportunities

- Foundational: T004–T008 together; T011, T012, T010 together; T016 ∥ T017 ∥ T018
- US1: T022–T024 tests together; T029 ∥ T030 ∥ T033
- US3: T042–T045 tests together
- After US3, US6, US7, US8, US9 can proceed in parallel by different developers (touching distinct files except noted shared ones)

## Parallel Example: User Story 3

```bash
Task: "Unit tests for reference parsing in apps/api/plane/tests/unit/git_sync/test_references.py"
Task: "Contract tests for webhook endpoints in apps/api/plane/tests/contract/git_sync/test_webhooks.py"
Task: "Contract tests for development endpoint in apps/api/plane/tests/contract/git_sync/test_development.py"
```

## Implementation Strategy

### MVP First

1. Phase 1 → Phase 2 (foundation)
2. US1 (connect) → US2 (link) → US3 (panel) → US4 (automation) — the four P1 stories form the usable MVP; validate with quickstart sections 2–3 (US1 alone is the smallest demo: a healthy connection)
3. Stop and validate before P2 work

### Incremental Delivery

1. Foundation → US1 → US2 → US3 → US4 (ship behind the workspace flag)
2. Add US5 (attribution), US6 (summary comment), US7 (actions), US8 (sync log), US9 (legacy migration) in any order after US4/US3
3. US10 (public API) last, then Polish and full locale translation

## Notes

- [P] = different files, no incomplete dependencies
- Migrations: generate with `makemigrations`, commit `migrations_lockfile.txt`; on lockfile conflicts delete and regenerate
- Legacy `plane/db/models/integration/github.py` and its views stay untouched (read-only UI only)
- Commit after each task or logical group
