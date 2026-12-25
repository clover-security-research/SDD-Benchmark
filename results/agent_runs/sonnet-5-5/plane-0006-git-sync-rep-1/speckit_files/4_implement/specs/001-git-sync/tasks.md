---

description: "Task list for Git Sync — GitHub & GitLab Development Integration"
---

# Tasks: Git Sync — GitHub & GitLab Development Integration

**Input**: Design documents from `/specs/001-git-sync/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (rest-api.md, public-api.md, webhooks.md), quickstart.md

**Tests**: Included. The plan and AGENTS.md require unit tests for every feature (pytest `unit`/`contract` markers in the Docker stack; frontend per-package framework). Test tasks come before implementation inside each story.

**Organization**: Tasks are grouped by user story (spec.md priorities P1 → P3) so each story can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1–US9 (maps to spec.md user stories)
- Every new `.py`, `.ts`, `.tsx` file needs the `COPYRIGHT.txt` header (see `COPYRIGHT_CHECK.md`)
- Field constraints are defined in `data-model.md`; tasks cite them as `data-model.md` `Entity.field` instead of restating them

## Path Conventions

Monorepo per plan.md: backend `apps/api/plane/…`, frontend `apps/web/…`, shared `packages/{types,services,i18n}/…`. Tests: `apps/api/plane/tests/{unit,contract}/git_sync/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Skeleton for the new packages

- [X] T001 Create backend package skeletons with COPYRIGHT headers: `apps/api/plane/db/models/git_sync/__init__.py`, `apps/api/plane/git_sync/__init__.py`, `apps/api/plane/git_sync/providers/__init__.py`, `apps/api/plane/app/views/git_sync/__init__.py`, `apps/api/plane/tests/unit/git_sync/__init__.py`, `apps/api/plane/tests/contract/git_sync/__init__.py`
- [X] T002 [P] Create frontend skeletons: `packages/types/src/git-sync.ts` (export from the package index), `packages/services/src/git-sync/index.ts`, `apps/web/store/git-sync/`, `apps/web/components/git-sync/`
- [X] T003 [P] Add test fixtures directory `apps/api/plane/tests/fixtures/git_sync/` with sample payloads: `gitlab_mr_opened.json`, `gitlab_mr_merged.json`, `gitlab_push.json`, `github_pr_opened.json`, `github_pr_merged.json`, `github_check_suite.json`, `github_installation.json`
- [X] T004 [P] Add instance configuration variables `GITHUB_APP_ID`, `GITHUB_APP_PRIVATE_KEY`, `GITHUB_APP_WEBHOOK_SECRET`, `GITHUB_APP_SLUG` (secrets with `is_encrypted: True`) and personal-connection OAuth client id/secret variables for GitHub and GitLab in `apps/api/plane/utils/instance_config_variables/` (and the registration command under `apps/api/plane/license/management/commands/`); no admin UI changes (FR-043)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Data model, security primitives and outbound client used by every story

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 [P] Implement `GitSyncWorkspaceSettings` in `apps/api/plane/db/models/git_sync/settings.py` per data-model.md (`GitSyncWorkspaceSettings.workspace`, `.enabled`, `.summary_comment_enabled`, `.default_mappings`, `.bot`, `.legacy_migrated_at`); define `MAPPING_KEYS` (`branch_created`, `pr_opened`, `pr_ready`, `pr_merged`, `pr_closed`)
- [X] T006 [P] Implement `GitSyncConnection` in `apps/api/plane/db/models/git_sync/connection.py` per data-model.md (`GitSyncConnection.provider`, `.kind`, `.owner`, `.shared_with_workspace`, `.base_url`, `.insecure_transport`, `.account_name`, `.provider_account_id`, `.installation_id`, `.app_id`, `.status`, `.status_detail`, `.credentials_encrypted`, `.webhook_secret_encrypted`, `.webhook_registration_status`, `.ca_bundle`, `.last_synced_at`) including both unique constraints and the `usable_by(user)` helper (owner always; others only when `shared_with_workspace`; workspace kind per workspace membership)
- [X] T007 [P] Implement `GitRepository` (data-model.md `GitRepository.host`, `.provider_id`, `.full_name`, `.default_branch`, `.visibility`, `.html_url`; unique `(host, provider_id)`; not workspace-scoped) in `apps/api/plane/db/models/git_sync/repository.py`
- [X] T008 [P] Implement `GitRepositoryLink` (data-model.md `GitRepositoryLink.workspace`, `.project`, `.repository`, `.connection`, `.mappings`, `.hide_drafts`, `.deleted_at`; conditional unique `(project, repository, connection)` where not deleted; `clean()` validating mapped states belong to the project and connection is workspace-owned) in `apps/api/plane/db/models/git_sync/link.py`
- [X] T009 [P] Implement `GitBranch`, `GitPullRequest`, `GitCommit` (data-model.md `GitBranch.*`, `GitPullRequest.state`, `GitPullRequest.is_draft`, `GitPullRequest.ci_status`, `GitPullRequest.body_excerpt`, `GitPullRequest.provider_updated_at`, `GitCommit.message`, `GitCommit.last_seen_at`; unique keys as listed) in `apps/api/plane/db/models/git_sync/objects.py`
- [X] T010 [P] Implement `GitWorkItemReference` (data-model.md `GitWorkItemReference.branch`/`.pull_request`/`.commit` exactly-one CHECK, `.found_in`, `.is_closing`, `.is_current`, `.applied_events`; three partial unique constraints) in `apps/api/plane/db/models/git_sync/reference.py`
- [X] T011 [P] Implement `GitSummaryComment` (data-model.md `GitSummaryComment.provider_comment_id`, `.fingerprint`, `.connection`, `.last_written_at`; unique `(workspace, pull_request)`) in `apps/api/plane/db/models/git_sync/summary_comment.py`
- [X] T012 [P] Implement `GitSyncDelivery` (data-model.md `GitSyncDelivery.delivery_id`, `.status`, `.payload`, `.received_at`, `.processed_at`, `.replay_count`; unique `(connection, delivery_id)`) and `GitSyncOutboundLog` (data-model.md `GitSyncOutboundLog.response_body`, `.repository_link`; index `(connection, created_at)`) in `apps/api/plane/db/models/git_sync/log.py`
- [X] T013 Re-export all models in `apps/api/plane/db/models/git_sync/__init__.py` and `apps/api/plane/db/models/__init__.py`; generate the migration with `cd apps/api && uv run python manage.py makemigrations db -n git_sync` (commits `apps/api/plane/db/migrations/0126_git_sync*.py` and the rewritten `apps/api/migrations_lockfile.txt`; never hand-edit the lockfile)
- [X] T014 [P] Add model unit tests (constraints: unique keys, exactly-one reference CHECK, soft-deleted link re-link, `usable_by`) in `apps/api/plane/tests/unit/git_sync/test_models.py`
- [X] T015 [P] Implement the `GitSyncError` hierarchy (destination blocked, provider error with status, auth, rate limited, not usable) in `apps/api/plane/git_sync/errors.py`
- [X] T016 [P] Implement strict secret wrapper over `plane.license.utils.encryption` (raise when non-empty ciphertext decrypts to empty) in `apps/api/plane/git_sync/secrets.py`; used for `GitSyncConnection.credentials_encrypted` and `GitSyncConnection.webhook_secret_encrypted`
- [X] T017 [P] Implement secret masking (header names, URL userinfo and token query params, JSON key patterns, known-credential values; runs before persisting) in `apps/api/plane/git_sync/masking.py`, with tests in `apps/api/plane/tests/unit/git_sync/test_masking.py` (FR-008, FR-038, SC-005)
- [X] T018 Add backwards-compatible `verify` (CA bundle path) option to `pinned_fetch` / `pinned_fetch_following_redirects` in `apps/api/plane/utils/url_security.py`, with regression tests in the existing url_security test module under `apps/api/plane/tests/unit/` (research R-02)
- [X] T019 Implement the outbound client in `apps/api/plane/git_sync/client.py`: destination policy (loopback/link-local/unspecified/multicast always refused; RFC1918/ULA refused on Plane Cloud, allowed via `allowed_ips` on self-managed), own redirect loop re-validating each hop and dropping `Authorization`/`PRIVATE-TOKEN`/cookies on host change, per-call temp CA bundle from `GitSyncConnection.ca_bundle`, connect/read timeouts, retry with `Retry-After`/`X-RateLimit-Reset` (≤5 attempts), Redis token bucket of 50 calls/s per connection, pagination capped at 5,000 with `truncated`, and masked `GitSyncOutboundLog` writes (body ≤ 2048 bytes per `GitSyncOutboundLog.response_body`) (depends on T012, T015–T018)
- [X] T020 [P] Client unit tests (redirect to blocked address, credential not forwarded cross-host, plain-HTTP allowed, rate-limit retry, pagination cap, log masking) with provider HTTP faked at the `requests` layer in `apps/api/plane/tests/unit/git_sync/test_client.py`
- [X] T021 [P] Implement provider base interface in `apps/api/plane/git_sync/providers/base.py` (normalised event dataclasses for branch/PR/commit/CI/installation, `verify_signature`, list repositories, get default branch, create branch, create draft PR, upsert/edit comment, register webhook, test checks)
- [X] T022 [P] Implement workspace flag helper `git_sync_enabled(workspace_id)` in `apps/api/plane/git_sync/flags.py` (reads `GitSyncWorkspaceSettings.enabled`, default True when no row) and a DRF mixin/permission returning 404 when off (FR-043)
- [X] T023 [P] Implement permission classes in `apps/api/plane/app/permissions/` (or the existing permissions module): workspace-admin connection writes, workspace-member list, project-admin links, member+ actions; compose existing `WorkSpaceAdminPermission` / `ProjectAdminPermission` (research R-13)
- [X] T024 [P] Implement Git Sync bot service (`ensure_bot(workspace)` creating `User(is_bot=True, bot_type="GIT_SYNC_BOT")` with unusable password, storing `GitSyncWorkspaceSettings.bot`, `add_bot_to_project(project)` as Member; excluded from member/seat counts) in `apps/api/plane/git_sync/bot.py`, with tests in `apps/api/plane/tests/unit/git_sync/test_bot.py` (FR-030)
- [X] T025 [P] Add shared DTO types (Connection, Repository, Link, Mappings, Development, SyncLog entries, Settings, TestConnection result) in `packages/types/src/git-sync.ts` per contracts/rest-api.md shapes
- [X] T026 [P] Add typed API service extending `APIService` in `packages/services/src/git-sync/git-sync.service.ts` covering all endpoints in contracts/rest-api.md, exported from `packages/services/src/git-sync/index.ts`
- [X] T027 [P] Create MobX `GitSyncStore` skeleton (connections, links, settings, development, log observables) in `apps/web/store/git-sync/git-sync.store.ts` and register it in the root store under `apps/web/store/`
- [X] T028 [P] Add `git-sync` i18n namespace: `packages/i18n/src/locales/en/git-sync.json` (source) and every other locale folder with identical keys (follow the `translate` skill), register the namespace in `packages/i18n/src`; verify with `pnpm --filter=@plane/i18n sync:check`
- [X] T029 [P] Add routes in `apps/web/app/routes/core.ts` and page shells for workspace settings "Git Sync", project settings "Git Sync" and profile "Connections" (nav entries gated by the flag from `GitSyncWorkspaceSettings.enabled`)

**Checkpoint**: Foundation ready — user story implementation can begin

---

## Phase 3: User Story 1 - Connect a Git provider and link repositories (Priority: P1) 🎯 MVP

**Goal**: Admins create/test connections (GitHub App, GHES, GitLab incl. private networks); project admins link repositories and set automation mappings.

**Independent Test**: As workspace admin add a self-managed GitLab connection in the UI, run *Test connection*, save (webhook URL + one-time secret shown), then as project admin link a repo and set mappings — no host config change (spec US1).

### Tests for User Story 1

- [X] T030 [P] [US1] Contract tests for connection endpoints (create/list/get/patch/delete, role checks FR-009, never-serialized secrets, `webhook_secret` only on create/regenerate, destination_blocked 400) in `apps/api/plane/tests/contract/git_sync/test_connections.py`
- [X] T031 [P] [US1] Contract tests for test-connection output (status, elapsed_ms, 2 KB `body_excerpt`, distinguishes 401 / SSO redirect / proxy error / 404) in `apps/api/plane/tests/contract/git_sync/test_connection_test.py`
- [X] T032 [P] [US1] Contract tests for link endpoints (create/list/patch/unlink, mapped states belong to project, same repo in two projects works, project-admin-only, non-admin 403, repository browser cap 5,000 + `truncated`) in `apps/api/plane/tests/contract/git_sync/test_links.py`
- [X] T033 [P] [US1] Unit tests for GitHub/GitLab provider connection checks, repository listing, webhook auto-registration outcome in `apps/api/plane/tests/unit/git_sync/test_providers_connect.py`

### Implementation for User Story 1

- [X] T034 [P] [US1] Implement GitLab provider (PRIVATE-TOKEN auth, version + group checks, list projects, group webhook registration → `GitSyncConnection.webhook_registration_status`) in `apps/api/plane/git_sync/providers/gitlab.py`
- [X] T035 [P] [US1] Implement GitHub provider (RS256 App JWT with PyJWT, installation token exchange cached encrypted in Redis, github.com via instance config and GHES via `GitSyncConnection.app_id`, version/installation checks, list installation repositories) in `apps/api/plane/git_sync/providers/github.py`
- [X] T036 [US1] Implement connection serializers with explicit allow-lists (no `__all__`; only `has_credentials`/`webhook_secret_set`; derive `webhook_url`, `connected_by`, `usable`, `insecure_transport` from `GitSyncConnection.base_url`) in `apps/api/plane/app/serializers/git_sync.py`
- [X] T037 [US1] Implement connection views: list/create/retrieve/update/delete, `connections/test/`, `connections/<id>/test/`, `regenerate-webhook-secret/` (secret generated with `secrets.token_urlsafe(32)`, encrypted, returned once), automatic webhook registration, bot creation on first connection (T024), `GitHub installation` completion callback, in `apps/api/plane/app/views/git_sync/connections.py` (depends on T034–T036)
- [X] T038 [US1] Implement repository browser view `connections/<id>/repositories/` (uses `usable_by`, search + cursor, cap 5,000 with `truncated`) and link CRUD views (validate mappings use `MAPPING_KEYS`, prefill from `GitSyncWorkspaceSettings.default_mappings`, upsert `GitRepository`, add bot to project, soft-delete unlink) in `apps/api/plane/app/views/git_sync/repositories.py` and `apps/api/plane/app/views/git_sync/links.py`
- [X] T039 [US1] Implement workspace settings view `settings/` (GET member, PATCH admin: `enabled`, `summary_comment_enabled`, `default_mappings`) in `apps/api/plane/app/views/git_sync/settings.py`
- [X] T040 [US1] Wire URLs in `apps/api/plane/app/urls/git_sync.py` and register in `apps/api/plane/app/urls/__init__.py`; add OAuth start/callback stubs path registration deferred to US6
- [X] T041 [P] [US1] Frontend: workspace connections page (list with provider/account/base URL/connected-by/status, add-connection modal for GitHub App install / GHES / GitLab with CA bundle field, plain-HTTP warning, test-connection result panel showing status/elapsed/2 KB excerpt per check, one-time webhook secret dialog) in `apps/web/components/git-sync/connections/`
- [X] T042 [P] [US1] Frontend: project Git Sync settings (link repository modal with connection picker and searchable repository browser, automation mapping form for the five `GitRepositoryLink.mappings` keys, `hide_drafts` toggle, unlink) in `apps/web/components/git-sync/links/`
- [X] T043 [US1] Connect pages, store actions and service calls (T026/T027/T029) for workspace and project Git Sync pages in `apps/web/app/` and `apps/web/store/git-sync/`; add component unit tests for the mapping form and connection modal beside the components

**Checkpoint**: A link exists and is configurable; User Story 1 is independently testable

---

## Phase 4: User Story 2 - Work items show linked branches, PRs and commits (Priority: P1)

**Goal**: Signed webhook intake stores deliveries, Celery processes them, references attach to items, Development panel shows them.

**Independent Test**: With a linked repo, open "Fix login redirect (WEB-123)"; it appears on WEB-123's panel within 30 s with author, state, CI status (spec US2).

### Tests for User Story 2

- [X] T044 [P] [US2] Contract tests for webhook intake (202 stored+enqueued, 200 duplicate, identical 401 for bad secret / unknown / malformed / disabled connection, 413 over 5 MiB, flag-off → `skipped_disabled`, GitHub installation route verifies instance secret before lookup) in `apps/api/plane/tests/contract/git_sync/test_webhooks.py`
- [X] T045 [P] [US2] Unit tests for matcher (case-insensitive, `UTF-8` and unknown identifiers ignored, branch separators, cross-project same-workspace resolution, deleted items excluded) in `apps/api/plane/tests/unit/git_sync/test_matcher.py`
- [X] T046 [P] [US2] Unit tests for ingest (upsert out-of-order via `GitPullRequest.provider_updated_at`, identifier removed by edit → `GitWorkItemReference.is_current=False`, unlinked repo adds nothing but keeps history, cross-workspace isolation / forged GitLab host ignored, draft hiding) in `apps/api/plane/tests/unit/git_sync/test_ingest.py`
- [X] T047 [P] [US2] Contract tests for development panel endpoint (last 20 commits, guest-hidden item → 404, guest sees panel, hide-drafts) in `apps/api/plane/tests/contract/git_sync/test_development.py`

### Implementation for User Story 2

- [X] T048 [P] [US2] Add event normalisation to GitHub and GitLab providers (`push`, `create`/`delete`, `pull_request`, `check_suite`/`status`, `installation*`, `ping`; Push/Merge Request/Pipeline Hooks; others → ignored) and signature verification (`hmac.compare_digest`) in `apps/api/plane/git_sync/providers/github.py` and `providers/gitlab.py`
- [X] T049 [US2] Implement unauthenticated intake views (read capped body, verify, insert `GitSyncDelivery` with unique `(connection, delivery_id)` falling back to body SHA-256, `transaction.on_commit` enqueue, constant-time dummy compare for unknown connection) in `apps/api/plane/git_sync/webhooks.py` and mount `/api/git-sync/webhooks/github/` and `/api/git-sync/webhooks/<connection_id>/` in `apps/api/plane/urls.py` (CSRF-exempt)
- [X] T050 [P] [US2] Implement reference matcher (regex and batch resolution per research R-08, closing-keyword detection) in `apps/api/plane/git_sync/matcher.py`
- [X] T051 [US2] Implement ingest (repository identity from connection host + payload id, scope to links with `connection_id == delivery.connection_id`, upsert branch/PR/commit, create/refresh references, recompute `is_current`) in `apps/api/plane/git_sync/ingest.py` (depends on T048, T050)
- [X] T052 [US2] Implement Celery task `process_delivery` (flag check, status transitions of `GitSyncDelivery.status`, stores `processed_at`, retry, error logged with connection id only — FR-039) in `apps/api/plane/bgtasks/git_sync_task.py` and register in Celery config
- [X] T053 [US2] Implement development panel view (`projects/<pid>/issues/<issue_id>/development/`) reusing the work-item visibility queryset, newest 20 commits, hide-drafts per `GitRepositoryLink.hide_drafts` in `apps/api/plane/app/views/git_sync/development.py`; add URL in `apps/api/plane/app/urls/git_sync.py`
- [X] T054 [P] [US2] Frontend: Development panel in the work-item detail sidebar (branches, PRs with author/state/CI/Draft label, commits, provider links; empty state; no settings for guests) in `apps/web/components/git-sync/development-panel/` and mount it in the existing work-item detail sidebar under `apps/web/`
- [X] T055 [US2] Emit `git_sync.metric` structured log events (connections, links, referenced-PR share, event→panel latency from `received_at`/`processed_at`) in `apps/api/plane/git_sync/metrics.py` and call from T052 (FR-045)

**Checkpoint**: Events flow end to end into the panel; Stories 1–2 work independently

---

## Phase 5: User Story 3 - Automatic state changes attributed to the right person (Priority: P1)

**Goal**: Per-project mappings and closing keywords move items, credited to the right person, idempotent and never backwards.

**Independent Test**: Link a repo with "opened → In Review, merged → Done"; open/merge a PR referencing an item; verify state, actor, activity text (spec US3).

### Tests for User Story 3

- [X] T056 [P] [US3] Unit tests for automation (each mapping, unmapped no-op, closing keywords on PR merge and default-branch push, no move out of Completed group, re-delivery/replay once, merged-before-opened, unlinked project no change, monorepo per-project mappings) in `apps/api/plane/tests/unit/git_sync/test_automation.py`
- [X] T057 [P] [US3] Unit tests for attribution (personal connection → single email match → bot; zero/ambiguous match → bot; no permission escalation) in `apps/api/plane/tests/unit/git_sync/test_attribution.py`
- [X] T058 [P] [US3] Contract test for activity text/origin "via !N" and notification path in `apps/api/plane/tests/contract/git_sync/test_automation_activity.py`

### Implementation for User Story 3

- [X] T059 [P] [US3] Implement attribution resolver in `apps/api/plane/git_sync/attribution.py` (order per research R-09; uses `GitSyncConnection.provider_account_id`, `GitPullRequest.author_public_email`, `GitCommit.author_email`; resolved once per event)
- [X] T060 [US3] Implement automation engine in `apps/api/plane/git_sync/automation.py` (derive transition from stored PR state, record in `GitWorkItemReference.applied_events`, `select_for_update` on the issue, Completed-group guard, already-in-state skip, only items of projects linked through the delivery's connection, closing keywords → `pr_merged`/default-branch push)
- [X] T061 [US3] Emit activity through `issue_activity.delay(... origin="git_sync" ...)` with PR/commit link text in `apps/api/plane/git_sync/automation.py` and extend activity rendering/origin handling in `apps/api/plane/bgtasks/issue_activities_task.py` so the feed reads "moved WEB-123 to Done via !482" and label shows Git Sync bot clearly (FR-029, research R-10)
- [X] T062 [US3] Invoke automation from `process_delivery` after ingest in `apps/api/plane/bgtasks/git_sync_task.py` (depends on T052, T060)
- [X] T063 [P] [US3] Frontend: render Git Sync origin entries in the activity feed (link to PR/commit, bot label) in the existing activity components under `apps/web/components/` and add strings to the `git-sync` namespace in all locales (T028)

**Checkpoint**: Stories 1–3 (all P1) complete — MVP

---

## Phase 6: User Story 4 - Reviewers see work-item context on the PR (Priority: P2)

**Goal**: Exactly one in-place summary comment per PR with disclosure rules.

**Independent Test**: PR referencing two items → one comment; edit description / change item state → same comment edited (spec US4).

### Tests for User Story 4

- [X] T064 [P] [US4] Unit tests for summary render (details for private repo + linked project; identifier+link only for public repo or unlinked project; `<details>` above 10 items; hidden marker; fingerprint stable) in `apps/api/plane/tests/unit/git_sync/test_summary.py`
- [X] T065 [P] [US4] Unit tests for refresh task (create once, edit in place, 404 on edit → recreate once, re-adopt via marker, workspace switch off → nothing, debounce collapses bursts) in `apps/api/plane/tests/unit/git_sync/test_refresh_summary_comment.py`

### Implementation for User Story 4

- [X] T066 [US4] Implement summary renderer with disclosure rules, fingerprint (`GitSummaryComment.fingerprint`) and hidden marker in `apps/api/plane/git_sync/summary.py`
- [X] T067 [P] [US4] Add comment create/edit/find-by-marker to GitHub and GitLab providers in `apps/api/plane/git_sync/providers/github.py` and `providers/gitlab.py`
- [X] T068 [US4] Implement `refresh_summary_comment(pr_id)` task (Redis `SET NX EX 5` debounce, `apply_async(countdown=5)`, row lock create-vs-edit, written via `GitRepositoryLink.connection`, skip when `GitSyncWorkspaceSettings.summary_comment_enabled` is false) in `apps/api/plane/bgtasks/git_sync_task.py`
- [X] T069 [US4] Trigger refresh from PR delivery processing and from issue state/priority/assignee changes via a lightweight reference lookup hook (signal or the issue-activity task) in `apps/api/plane/git_sync/summary.py` and `apps/api/plane/bgtasks/issue_activities_task.py`
- [X] T070 [P] [US4] Frontend: summary-comment toggle in the workspace Git Sync settings page in `apps/web/components/git-sync/` using `settings/` PATCH

**Checkpoint**: Story 4 works independently of 5–9

---

## Phase 7: User Story 5 - Create a branch or open a draft PR from a work item (Priority: P2)

**Goal**: One-click branch/draft-PR creation through the link's connection.

**Independent Test**: *Create branch* on WEB-123 creates `web-123-<slug>` from the default branch and shows on the panel; *Open draft PR* opens a draft with the identifier in its title (spec US5).

### Tests for User Story 5

- [X] T071 [P] [US5] Unit tests for slug/branch name (`[a-z0-9-]`, ≤ 60 chars, identifier prefix) and actions (existing branch → 409, provider refusal → 502 with message, nothing partial, uses link's connection) in `apps/api/plane/tests/unit/git_sync/test_actions.py`
- [X] T072 [P] [US5] Contract tests for `development/branch/` and `development/pull-request/` (member can edit only; guest/viewer refused; multiple links need `link_id`) in `apps/api/plane/tests/contract/git_sync/test_actions.py`

### Implementation for User Story 5

- [X] T073 [P] [US5] Add create-branch and create-draft-PR calls to GitHub and GitLab providers in `apps/api/plane/git_sync/providers/github.py` and `providers/gitlab.py`
- [X] T074 [US5] Implement actions service in `apps/api/plane/git_sync/actions.py` (default-branch SHA lookup, ref creation, draft PR requiring existing branch, error mapping to the contract's `409`/`502`/`429`, ingest of the created branch so it appears on the item)
- [X] T075 [US5] Implement action views and URLs in `apps/api/plane/app/views/git_sync/actions.py` and `apps/api/plane/app/urls/git_sync.py`
- [X] T076 [P] [US5] Frontend: *Create branch* / *Open draft PR* buttons with repository chooser when several links, error messages, hidden for guests/viewers, in `apps/web/components/git-sync/actions/`

**Checkpoint**: Story 5 works independently

---

## Phase 8: User Story 6 - Personal connections (Priority: P2)

**Goal**: Members connect their own account via OAuth; sharing controls reach; status notifications.

**Independent Test**: A member connects from Profile → Connections; their PR merge is credited to them despite differing emails (spec US6).

### Tests for User Story 6

- [X] T077 [P] [US6] Contract tests for personal connections (owner-only edit/test/share/remove, `?mine=1`, listed-but-`usable:false` when unshared, browse/link refused until shared, share/unshare) in `apps/api/plane/tests/contract/git_sync/test_personal_connections.py`
- [X] T078 [P] [US6] Unit tests for OAuth start/callback state validation and connection health task (needs_reauthorization notifies owner; workspace connection notifies admins per `GitSyncConnection.status` transitions) in `apps/api/plane/tests/unit/git_sync/test_oauth_and_health.py`

### Implementation for User Story 6

- [X] T079 [US6] Implement OAuth authorize/callback views (`/auth/git-sync/<provider>/authorize/` and `/callback/`, signed state, instance-level OAuth app config from T004, stores encrypted tokens and `GitSyncConnection.provider_account_id`) in `apps/api/plane/authentication/views/` (or `apps/api/plane/app/views/git_sync/oauth.py`) with URL registration
- [X] T080 [US6] Implement share endpoint `connections/<id>/share/` and enforce `usable_by` in browse/link/action code paths (T038, T074) in `apps/api/plane/app/views/git_sync/connections.py`
- [X] T081 [US6] Implement connection health task and status transitions with notifications (uninstall/401/expiry → `needs_reauthorization` | `error` | `revoked`; recovery on re-auth or successful test) in `apps/api/plane/bgtasks/git_sync_task.py` and handle `installation` events in `apps/api/plane/git_sync/ingest.py`
- [X] T082 [P] [US6] Frontend: Profile → Connections page (connect/disconnect, share toggle, status "needs re-authorization") in `apps/web/components/git-sync/personal-connections/` and show unusable personal connections as disabled in the link picker (T042)

**Checkpoint**: Story 6 works independently

---

## Phase 9: User Story 7 - Diagnose problems with the sync log (Priority: P2)

**Goal**: 30-day sync log with masking, role filtering and replay.

**Independent Test**: Trigger a delivery and a failing outbound call; both appear with no credential visible; replay the delivery with no duplicate effects (spec US7).

### Tests for User Story 7

- [X] T083 [P] [US7] Contract tests for `log/` (direction/connection/cursor filters, workspace admin sees all, project admin only own links' rows via `GitSyncOutboundLog.repository_link`, masked fields, member refused) in `apps/api/plane/tests/contract/git_sync/test_log.py`
- [X] T084 [P] [US7] Unit tests for replay idempotency (replay sets `GitSyncDelivery.status` back to `received`, increments `replay_count`, no duplicate activity/comments) and cleanup task (30-day deliveries/outbound rows; commits unreferenced and unlinked for 90 days) in `apps/api/plane/tests/unit/git_sync/test_replay_cleanup.py`

### Implementation for User Story 7

- [X] T085 [US7] Implement log list view and replay view (`log/`, `log/deliveries/<id>/replay/`) with role filtering in `apps/api/plane/app/views/git_sync/log.py` and URLs
- [X] T086 [US7] Implement `git_sync_cleanup` Celery beat task (daily) in `apps/api/plane/bgtasks/git_sync_task.py` and register the schedule in the Celery beat config under `apps/api/plane/celery.py`
- [X] T087 [P] [US7] Frontend: sync log table with inbound/outbound filters, entry detail (headers, body excerpt, payload), replay button in `apps/web/components/git-sync/sync-log/`

**Checkpoint**: Story 7 works independently

---

## Phase 10: User Story 8 - Existing GitHub integration data migrates safely (Priority: P2)

**Goal**: One-time, idempotent, atomic migration of legacy data per workspace.

**Independent Test**: A workspace with legacy repositories and syncs gets an equivalent connection, repositories and links on first settings visit; second visit adds nothing; legacy rows untouched (spec US8).

### Tests for User Story 8

- [X] T088 [P] [US8] Unit tests for `migrate_workspace` (mapping per data-model.md Legacy mapping, connection `needs_reauthorization`, repository de-duplication across workspaces, atomic rollback on failure leaving `GitSyncWorkspaceSettings.legacy_migrated_at` unset, twice → no duplicates, legacy rows unchanged) in `apps/api/plane/tests/unit/git_sync/test_legacy_migration.py`

### Implementation for User Story 8

- [X] T089 [US8] Implement `migrate_workspace(workspace)` (advisory lock, one `transaction.atomic()`, `get_or_create` on unique keys, credentials copied encrypted only if valid) in `apps/api/plane/git_sync/legacy_migration.py`
- [X] T090 [US8] Add `migrate-legacy/` view and call it on the first admin GET of `settings/` in `apps/api/plane/app/views/git_sync/settings.py` and URLs
- [X] T091 [P] [US8] Frontend: make the legacy GitHub integration page read-only with a banner linking to Git Sync in `apps/web/components/integration/github/` and add banner strings to the `git-sync` namespace in all locales

**Checkpoint**: Story 8 works independently

---

## Phase 11: User Story 9 - Automation via the public API (Priority: P3)

**Goal**: Read-only development data and links list/create via API key.

**Independent Test**: With an API key create a link, list links, and read an item's development data; permissions mirror the UI (spec US9).

### Tests for User Story 9

- [X] T092 [P] [US9] Contract tests for the three public endpoints (non-admin POST 403, write on development → 405, hidden item → 404, link shape equals app API) in `apps/api/plane/tests/contract/api/test_git_sync_public.py`

### Implementation for User Story 9

- [X] T093 [US9] Implement public views with `plane/utils/openapi` decorators in `apps/api/plane/api/views/git_sync.py`, reusing app-API link creation logic from `apps/api/plane/app/views/git_sync/links.py` and the public work-item queryset for visibility
- [X] T094 [US9] Add URLs in `apps/api/plane/api/urls/git_sync.py` and register in `apps/api/plane/api/urls/__init__.py`

**Checkpoint**: All user stories independently functional

---

## Phase 12: Polish & Cross-Cutting Concerns

- [X] T095 [P] Cross-tenant isolation test suite (SC-007: delivery on one workspace's connection creates nothing in another; forged repo id / GitLab host mismatch ignored+logged) in `apps/api/plane/tests/contract/git_sync/test_isolation.py`
- [X] T096 [P] Credential-leak sweep test (SC-005): create connection, run flows, assert no secret in any API response, `GitSyncOutboundLog`, `GitSyncDelivery.payload`, error logs in `apps/api/plane/tests/contract/git_sync/test_no_secrets.py`
- [X] T097 [P] Webhook ack latency and 401 timing-parity checks in `apps/api/plane/tests/contract/git_sync/test_webhook_timing.py`
- [X] T098 [P] Verify COPYRIGHT headers on all new `.py/.ts/.tsx` files; run `pnpm fix` and `pnpm check` (format, OxLint, types), `uv run ruff check .` in `apps/api`
- [X] T099 [P] Run `pnpm --filter=@plane/i18n sync:check` and fix missing keys across all locales
- [X] T100 Run full backend suite via `docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests`, confirm `tests/unit/db/test_migrations_lockfile.py` passes
- [X] T101 Run the `quickstart.md` end-to-end scenario (GitLab-style fake; steps 1–6 and spot checks) and record any deviations
- [X] T102 [P] Confirm bot excludes from billable seat/member counts (`is_bot` filters in member-count helpers) and that auth adapters reject `is_bot` sign-in (research R-09 verification notes); add tests in `apps/api/plane/tests/unit/git_sync/test_bot.py`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** blocks all stories
- **US1 (P1)** → needs Phase 2 only
- **US2 (P1)** → needs Phase 2; needs links from US1 to test end to end (use model factories for independent tests)
- **US3 (P1)** → needs US2 ingest/references (extends `process_delivery`)
- **US4 (P2)** → needs US2 (PR objects/references); touches US3 activity task file
- **US5 (P2)** → needs US1 (links/providers); ingest from US2 for panel display
- **US6 (P2)** → needs US1 connections; attribution benefit lands with US3
- **US7 (P2)** → needs Phase 2 client/log models and US2 delivery processing for replay
- **US8 (P2)** → needs Phase 2 models and US1 settings view
- **US9 (P3)** → needs US1 link logic and US2 development queries
- **Polish (12)** → after desired stories

### Within Each Story

Tests first (must fail) → providers/services → views/URLs → frontend. Tasks editing the same file (`providers/github.py`, `providers/gitlab.py`, `bgtasks/git_sync_task.py`, `app/urls/git_sync.py`, `settings.py` view) are sequential across stories.

### Parallel Opportunities

- Phase 2: T005–T012 (models, different files) in parallel; T015–T017, T021–T029 in parallel after T013
- US1: T030–T033 tests together; T034/T035 providers together; T041/T042 frontend together
- US2: T044–T047 tests together; T048/T050 together; T054 frontend alongside backend
- After Phase 2, different developers can take US1, US7 (backend), US8 in parallel

## Parallel Example: User Story 1

```bash
Task: "Contract tests for connection endpoints in apps/api/plane/tests/contract/git_sync/test_connections.py"
Task: "Contract tests for link endpoints in apps/api/plane/tests/contract/git_sync/test_links.py"
Task: "Implement GitLab provider in apps/api/plane/git_sync/providers/gitlab.py"
Task: "Implement GitHub provider in apps/api/plane/git_sync/providers/github.py"
Task: "Frontend connections page in apps/web/components/git-sync/connections/"
```

## Implementation Strategy

### MVP First (P1 stories: US1 → US2 → US3)

1. Phase 1 Setup → Phase 2 Foundational
2. US1 → validate connection + link flow independently
3. US2 → validate events reach the panel
4. US3 → validate automation and attribution; **STOP and VALIDATE** (MVP = US1–US3, matching the three P1 stories; US1 alone is the smallest demonstrable slice)

### Incremental Delivery

Add US4 → US5 → US6 → US7 → US8 (legacy migration must ship before legacy model removal) → US9, validating each independently; finish with Phase 12.

## Notes

- [P] = different files, no dependencies on incomplete tasks
- Generate migrations only with `makemigrations`; never edit `migrations_lockfile.txt`
- Credentials must never appear in responses, logs, sync log or Sentry (FR-008, SC-005)
- Commit after each task or logical group; stop at any checkpoint to validate
