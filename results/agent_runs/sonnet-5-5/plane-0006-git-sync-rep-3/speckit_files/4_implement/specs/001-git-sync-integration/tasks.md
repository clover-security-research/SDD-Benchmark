---

description: "Task list for Git Sync — GitHub & GitLab Development Integration"
---

# Tasks: Git Sync — GitHub & GitLab Development Integration

**Input**: Design documents from `/specs/001-git-sync-integration/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (rest-api.md, webhooks.md, provider-adapter.md), quickstart.md

**Tests**: Included. plan.md and AGENTS.md require unit tests for every feature ("tests are written alongside each story"). Within a story, write the test tasks first and confirm they fail before implementing.

**Organization**: Tasks are grouped by user story (priority order from spec.md) so each can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story (US1–US9) from spec.md
- All paths are relative to the repository root

## Path Conventions

- Backend: `apps/api/plane/` (models `db/models/git_sync/`, domain `git_sync/`, views `app/views/git_sync/`, public API `api/`, tasks `bgtasks/`, tests `tests/{unit,contract}/git_sync/`)
- Frontend: `apps/web/` (pages under `app/(all)/[workspaceSlug]/(settings)/settings/...`, `components/git-sync/`, `services/git-sync.service.ts`, `store/git-sync/`)
- Shared: `packages/types/src/git-sync.ts`, `packages/constants/src/`, `packages/i18n/src/locales/<lang>/git-sync.json`
- **Every new `.py`, `.ts`, `.tsx` file MUST start with the `COPYRIGHT.txt` header** (see `COPYRIGHT_CHECK.md`).
- **Constraint citations**: "data-model.md `Entity.field`" means the implementing task MUST follow the canonical field definition (type, nullability, enums, uniqueness, defaults) in `specs/001-git-sync-integration/data-model.md`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Scaffolding for the new modules.

- [X] T001 Create backend package skeletons with COPYRIGHT headers: `apps/api/plane/db/models/git_sync/__init__.py`, `apps/api/plane/git_sync/__init__.py`, `apps/api/plane/git_sync/providers/__init__.py`, `apps/api/plane/app/views/git_sync/__init__.py`, `apps/api/plane/tests/unit/git_sync/__init__.py`, `apps/api/plane/tests/contract/git_sync/__init__.py`
- [X] T002 [P] Create frontend skeleton directories/files: `apps/web/components/git-sync/`, `apps/web/store/git-sync/`, `apps/web/services/git-sync.service.ts` (empty typed class)
- [X] T003 [P] Add shared TS types for connections, repositories, links, development data, sync log, settings in `packages/types/src/git-sync.ts` and export from the package index
- [X] T004 [P] Add Git Sync endpoint constants per contracts/rest-api.md in `packages/constants/src/git-sync.ts` and export from the package index
- [X] T005 [P] Create the `git-sync` i18n namespace with `en` source strings (grows per story) in `packages/i18n/src/locales/en/git-sync.json`, and register the namespace in `packages/i18n/src` loaders; use the `translate` skill for the other locales (done in T109)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, migration, secure HTTP client, redaction, provider adapter base, permissions, settings/flag. No user story can start before this phase is complete.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Tests (write first)

- [X] T006 [P] Unit tests for redaction (Authorization, Private-Token, X-Gitlab-Token, X-Hub-Signature*, tokens in URLs/JSON, PEM blocks) in `apps/api/plane/tests/unit/git_sync/test_redaction.py`
- [X] T007 [P] Unit tests for destination policy (strict blocks loopback/link-local/metadata/internal on every redirect hop and re-resolution; permissive allows RFC1918/loopback but blocks 169.254.0.0/16; credentials only sent to the connection's host; CA bundle used) in `apps/api/plane/tests/unit/git_sync/test_http_policy.py`
- [X] T008 [P] Unit tests for model constraints (personal ⇒ owner, unique indexes, one-of reference target check) in `apps/api/plane/tests/unit/git_sync/test_models.py`

### Implementation

- [X] T009 [P] Implement `Connection` model with write-only encrypted columns (Fernet via `plane/license/utils/encryption.py`) in `apps/api/plane/db/models/git_sync/connection.py`; fields/constraints per data-model.md `Connection.kind`, `Connection.owner`, `Connection.provider`, `Connection.base_url`, `Connection.status`, `Connection.credentials_enc`, `Connection.webhook_token`, `Connection.webhook_secret_enc`, `Connection.ca_bundle_enc`, `Connection.allow_workspace_use`
- [X] T010 [P] Implement `Repository` (instance-wide, not workspace-scoped) in `apps/api/plane/db/models/git_sync/repository.py` per data-model.md `Repository.host`, `Repository.provider_repo_id`, `Repository.visibility`
- [X] T011 [P] Implement `RepositoryLink` (`ProjectBaseModel`) in `apps/api/plane/db/models/git_sync/repository_link.py` per data-model.md `RepositoryLink.status`, `RepositoryLink.hide_draft_prs`, `RepositoryLink.mapping_branch_created`, `RepositoryLink.mapping_pr_opened`, `RepositoryLink.mapping_pr_ready`, `RepositoryLink.mapping_pr_merged`, `RepositoryLink.mapping_pr_closed`
- [X] T012 [P] Implement `Branch`, `PullRequest`, `Commit` in `apps/api/plane/db/models/git_sync/provider_objects.py` per data-model.md `PullRequest.state`, `PullRequest.ci_status`, `PullRequest.number`, `Commit.sha`, `Commit.author_email_unverified`
- [X] T013 [P] Implement `WorkItemReference` (exactly-one-target check constraint) and `AutomationLedger` in `apps/api/plane/db/models/git_sync/reference.py` per data-model.md `WorkItemReference.source`, `WorkItemReference.is_closing`, `AutomationLedger.event_kind`
- [X] T014 [P] Implement `PullRequestComment` in `apps/api/plane/db/models/git_sync/pr_comment.py` per data-model.md `PullRequestComment.fingerprint`
- [X] T015 [P] Implement `EventDelivery` in `apps/api/plane/db/models/git_sync/event_delivery.py` per data-model.md `EventDelivery.status`, `EventDelivery.delivery_id`, `EventDelivery.replay_of`
- [X] T016 [P] Implement `SyncLogEntry` with `(workspace, created_at)` index in `apps/api/plane/db/models/git_sync/sync_log.py` per data-model.md `SyncLogEntry.direction`, `SyncLogEntry.body_excerpt`
- [X] T017 [P] Implement `GitSyncWorkspaceSetting` in `apps/api/plane/db/models/git_sync/workspace_setting.py` per data-model.md `GitSyncWorkspaceSetting.enabled`, `GitSyncWorkspaceSetting.pr_comments_enabled`, `GitSyncWorkspaceSetting.public_repo_comment_detail`, `GitSyncWorkspaceSetting.legacy_migrated_at`, `GitSyncWorkspaceSetting.bot_user`
- [X] T018 Export all models from `apps/api/plane/db/models/git_sync/__init__.py` and register in `apps/api/plane/db/models/__init__.py` (depends on T009–T017)
- [X] T019 Generate the migration with `cd apps/api && uv run python manage.py makemigrations db -n git_sync_models`; commit the updated `apps/api/migrations_lockfile.txt` (never hand-edit) (depends on T018)
- [X] T020 Implement `apps/api/plane/git_sync/redaction.py` (depends on T006)
- [X] T021 Extend `apps/api/plane/utils/url_security.py` with a backward-compatible destination policy parameter (`strict`/`permissive`) and per-connection CA bundle support; add the `GIT_SYNC_DESTINATION_POLICY` setting in `apps/api/plane/settings/common.py` (depends on T007)
- [X] T022 Implement `apps/api/plane/git_sync/http.py`: pinned client over `pinned_fetch_following_redirects`, host-bound credential attachment, CA bundle handling, redaction, sync-log write hook (writes `SyncLogEntry` outbound rows with ≤2 KB excerpt), Redis token bucket 50 calls/s/connection, 429/5xx retry honoring wait hints (depends on T016, T020, T021)
- [X] T023 [P] Define the provider adapter interface, `NormalizedEvent`, `CheckResult`, `RepoInfo`, `ProviderError` per contracts/provider-adapter.md in `apps/api/plane/git_sync/providers/base.py`
- [X] T024 [P] Implement GitHub/GHES adapter (App JWT RS256 via PyJWT, installation tokens, configurable base URL/API path, `verify_webhook`, `parse_webhook`, `test_connection`, `list_repositories`, `get_repository`, `register_webhook`) in `apps/api/plane/git_sync/providers/github.py` and `ghes.py` (depends on T022, T023)
- [X] T025 [P] Implement GitLab adapter (PAT/group token, `X-Gitlab-Token` verify, parse `Push Hook`/`Merge Request Hook`/`Pipeline Hook`, list/get repository, register webhook, test connection) in `apps/api/plane/git_sync/providers/gitlab.py` (depends on T022, T023)
- [X] T026 Add provider registry `get_adapter(connection)` in `apps/api/plane/git_sync/providers/__init__.py` (depends on T024, T025)
- [X] T027 [P] Implement permission helpers (workspace admin, project admin, issue view/edit via existing guest-visibility querysets, personal-connection consent) in `apps/api/plane/git_sync/permissions.py` and DRF permission classes in `apps/api/plane/app/permissions/git_sync.py`
- [X] T028 [P] Implement per-workspace Git Sync bot (`User(is_bot=True, bot_type="git_sync")`, unusable password, minimal-role membership; verify seat counting excludes `is_bot`) in `apps/api/plane/git_sync/bot.py` (depends on T017)
- [X] T029 [P] Implement settings endpoints `GET/PATCH /workspaces/{slug}/git-sync/settings/` (get-or-create row; self-managed default-on from instance default; beta-flag gating helper used by every Git Sync view) in `apps/api/plane/app/views/git_sync/settings.py`, serializer in `apps/api/plane/app/serializers/git_sync.py`, URLs in `apps/api/plane/app/urls/git_sync.py` registered in `apps/api/plane/app/urls/__init__.py` (depends on T017, T027)
- [X] T030 [P] Add github.com App id/private key/webhook secret and GitHub/GitLab OAuth client id/secret to instance config variables (encrypted, admin-managed) in `apps/api/plane/utils/instance_config_variables/`
- [X] T031 [P] Frontend base: `GitSyncStore` skeleton registered in the root store (`apps/web/store/git-sync/index.ts`) and service methods for settings in `apps/web/services/git-sync.service.ts` (depends on T003, T004)

**Checkpoint**: Foundation ready — user stories can begin.

---

## Phase 3: User Story 1 - Workspace admin connects self-managed GitLab/GHES (Priority: P1) 🎯 MVP

**Goal**: Admins create, test, list, edit and remove workspace connections (GitHub App, GHES, GitLab) with write-only secrets and webhook details shown once.

**Independent Test**: As workspace admin, add a self-managed GitLab connection against a mocked instance, run Test connection, save, see it listed as active with webhook address; secret is never returned afterwards; a non-admin is refused.

### Tests for User Story 1

- [X] T032 [P] [US1] Contract tests for connections API (admin-only create/edit/delete, member list, refusal for non-admin, no secrets in any response, secret shown once) in `apps/api/plane/tests/contract/git_sync/test_connections_api.py`
- [X] T033 [P] [US1] Unit tests for test-connection result classification (wrong token vs HTML/SSO page vs 404 path), 2 KB excerpt cap, plain-HTTP warning in `apps/api/plane/tests/unit/git_sync/test_connection_test.py`
- [X] T034 [P] [US1] SC-006 sentinel-secret test: seed sentinel secrets and assert none appear in serializer output, log records, or sync log entries in `apps/api/plane/tests/unit/git_sync/test_secret_leak.py`

### Implementation for User Story 1

- [X] T035 [US1] Connection serializers (write-only credentials/ca_bundle, `has_*` booleans, `is_insecure_http`, base_url scheme validation per data-model.md `Connection.base_url`) in `apps/api/plane/app/serializers/git_sync.py`
- [X] T036 [US1] Implement `apps/api/plane/git_sync/connections.py`: create (generate `webhook_token` + secret, encrypt, attempt automatic webhook registration), test-connection orchestration, credential replace, delete (depends on T026, T028)
- [X] T037 [US1] Connection views: list (any member), create, PATCH/DELETE, `test/` in `apps/api/plane/app/views/git_sync/connections.py` and URLs in `apps/api/plane/app/urls/git_sync.py` (depends on T035, T036)
- [X] T038 [US1] Status transitions and `status_detail` (no secrets) for `active/needs_reauth/suspended/error` per data-model.md `Connection.status` in `apps/api/plane/git_sync/connection_status.py`
- [X] T039 [P] [US1] Frontend store/service methods for connections in `apps/web/store/git-sync/connection.store.ts` and `apps/web/services/git-sync.service.ts`
- [X] T040 [P] [US1] Connection form with CA bundle upload, plain-HTTP warning, per-check test results (status/time/excerpt) in `apps/web/components/git-sync/connection-form.tsx` and `connection-test-results.tsx`
- [X] T041 [US1] Workspace settings page listing connections (provider, login, base URL, connected by, status), webhook address/secret shown-once dialog, in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/git-sync/page.tsx` plus a sidebar/settings nav entry and route registration (depends on T039, T040)
- [X] T042 [US1] Add US1 strings to `packages/i18n/src/locales/en/git-sync.json`

**Checkpoint**: US1 independently functional (MVP).

---

## Phase 4: User Story 2 - Project lead links repositories and sets automation (Priority: P1)

**Goal**: Project admins browse/search a connection's repositories, link them to projects (many-to-many), and edit per-link mappings.

**Independent Test**: Link one repository to two projects with different mappings; both links list it and keep independent mappings; non-admin refused; unlink retains history.

### Tests for User Story 2

- [X] T043 [P] [US2] Contract tests for repositories browse (cap 5,000 + `truncated`, search, personal-connection consent) and links CRUD (project-admin only, 400 when connection cannot access repo, unlink keeps history) in `apps/api/plane/tests/contract/git_sync/test_links_api.py`
- [X] T044 [P] [US2] Unit tests for repository get-or-create on `(host, provider_repo_id)` and multi-project linking in `apps/api/plane/tests/unit/git_sync/test_repository_linking.py`

### Implementation for User Story 2

- [X] T045 [US2] Repository/link serializers (mappings as nullable State FKs validated to the link's project) in `apps/api/plane/app/serializers/git_sync.py`
- [X] T046 [US2] Implement `apps/api/plane/git_sync/linking.py`: normalize host, get-or-create `Repository`, access verification via `get_repository`, create link (default mappings from workspace settings per data-model.md `GitSyncWorkspaceSetting`), soft-delete unlink (depends on T026)
- [X] T047 [US2] Repository browse view `GET .../connections/{id}/repositories/` in `apps/api/plane/app/views/git_sync/repositories.py` (project admin; personal connection requires `Connection.allow_workspace_use`; truncated flag) (depends on T027, T046)
- [X] T048 [US2] Link views `GET/POST .../projects/{pid}/git-sync/links/` and `PATCH/DELETE .../links/{id}/` in `apps/api/plane/app/views/git_sync/links.py` + URLs (depends on T045, T046)
- [X] T049 [P] [US2] Frontend link store/service in `apps/web/store/git-sync/link.store.ts`
- [X] T050 [P] [US2] Repository picker (search, truncation notice) and mapping editor components in `apps/web/components/git-sync/repo-picker.tsx` and `mapping-editor.tsx`
- [X] T051 [US2] Project settings page in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/projects/[projectId]/git-sync/page.tsx` with hide-draft-PRs option and project settings nav entry (depends on T049, T050)
- [X] T052 [US2] Add US2 strings to `packages/i18n/src/locales/en/git-sync.json`

**Checkpoint**: US1 + US2 work independently.

---

## Phase 5: User Story 3 - Work items show branches, PRs/MRs, commits, CI (Priority: P1)

**Goal**: Signed webhooks are ingested, references extracted, provider objects stored, and shown in a Development panel within 30 s with idempotency.

**Independent Test**: POST a signed MR/PR payload mentioning `WEB-123`: 202, panel lists it with correct state/CI; redelivery returns 200 with no duplicates; bad signature returns identical empty 401.

### Tests for User Story 3

- [X] T053 [P] [US3] Unit tests for reference extraction (case-insensitive, multi-identifier, `UTF-8`/`SHA-256` ignored, unknown/other-workspace ignored, closing keywords) in `apps/api/plane/tests/unit/git_sync/test_references.py`
- [X] T054 [P] [US3] Contract tests for webhook endpoints (valid→202, duplicate→200, bad/missing/unknown→identical empty 401 with nothing stored) using real-payload fixtures in `apps/api/plane/tests/contract/git_sync/test_webhooks.py` and fixtures under `apps/api/plane/tests/fixtures/git_sync/`
- [X] T055 [P] [US3] Unit tests for webhook processing (monorepo fan-out to multiple links, link-less cross-project reference shown, force-push/deleted branch, reopened/converted-draft/reverted state, rename/delete repository marks links broken) in `apps/api/plane/tests/unit/git_sync/test_webhook_processing.py`
- [X] T056 [P] [US3] Contract tests for development panel endpoint (guest/restricted visibility, no data for invisible items, last 20 commits, `hide_draft_prs`) in `apps/api/plane/tests/contract/git_sync/test_development_api.py`

### Implementation for User Story 3

- [X] T057 [P] [US3] Implement `apps/api/plane/git_sync/references.py` (regex, closing keywords, single-query resolution against `Project.identifier` + `Issue.sequence_id` within the workspace) (depends on T053)
- [X] T058 [US3] Webhook receiver views for `POST /api/git-sync/webhooks/github/` and `/{connection_token}/` (signature/token verify constant-time, identical empty 401, insert `EventDelivery` with unique key, enqueue, 202/200) in `apps/api/plane/app/views/git_sync/webhooks.py` with URLs in `apps/api/plane/app/urls/git_sync.py` (no session auth, CSRF-exempt, throttle-safe) (depends on T026)
- [X] T059 [US3] Implement `apps/api/plane/bgtasks/git_sync_webhook_task.py`: load delivery, `parse_webhook`, resolve links by provider repo id, upsert branch/PR/commit, create `WorkItemReference` rows (including link-less), handle repo rename/delete and installation events, mark delivery status, write inbound `SyncLogEntry`, record event→panel latency (depends on T057, T058)
- [X] T060 [US3] Development panel read endpoint `GET .../issues/{iid}/development/` with visibility querysets and draft filtering in `apps/api/plane/app/views/git_sync/development.py` and serializer (depends on T027, T059)
- [X] T061 [P] [US3] Frontend development store/service in `apps/web/store/git-sync/development.store.ts`
- [X] T062 [US3] Development panel (branches, PRs with state/CI/draft marker, last 20 commits, provider links) in `apps/web/components/git-sync/development-panel.tsx`, mounted in the work-item detail sidebar/section (depends on T061)
- [X] T063 [US3] Add US3 strings to `packages/i18n/src/locales/en/git-sync.json`

**Checkpoint**: US1–US3 functional: connect, link, see development data.

---

## Phase 6: User Story 4 - Automatic state changes with correct attribution (Priority: P2)

**Goal**: Mapped PR events and closing keywords move items, idempotently, never out of Completed groups, credited to verified user or bot.

**Independent Test**: Open then merge a PR referencing an item with mappings: In Review then Done; attribution and activity text correct; replay causes no change.

### Tests for User Story 4

- [X] T064 [P] [US4] Unit tests for automation (each mapped event, unmapped no-op, closed-without-merge default no-op, Completed-group guard, ledger idempotency on redelivery/replay, automation only for linked projects, closing keyword on merge and on default-branch push) in `apps/api/plane/tests/unit/git_sync/test_automation.py`
- [X] T065 [P] [US4] Unit tests for attribution (personal connection match, verified-email match, unverified/commit-author email → bot, outside contributor → bot) in `apps/api/plane/tests/unit/git_sync/test_attribution.py`

### Implementation for User Story 4

- [X] T066 [P] [US4] Implement `apps/api/plane/git_sync/attribution.py` (order per FR-021 and research R8; uses adapter `resolve_actor`) (depends on T065)
- [X] T067 [US4] Implement `apps/api/plane/git_sync/automation.py` (state mapping per link, Completed-group guard, ledger row in the same transaction per data-model.md `AutomationLedger.event_kind`, activity with origin `git_sync` and PR/commit link, "X moved WEB-123 to Done via !482" text) using existing issue activity task(s) (depends on T064, T066)
- [X] T068 [US4] Invoke automation per link from `apps/api/plane/bgtasks/git_sync_webhook_task.py` for branch_created/pr_opened/pr_ready/pr_merged/pr_closed/push events (depends on T067, T059)
- [X] T069 [US4] Ensure the bot is created on first connection and added to projects with linked repositories (minimal role) in `apps/api/plane/git_sync/connections.py` and `linking.py` (depends on T028)
- [X] T070 [P] [US4] Render `git_sync` origin activity text in the work-item activity UI in `apps/web/components/issues/issue-detail/issue-activity/` (locate the existing activity renderer) with the PR/commit link
- [X] T071 [US4] Add US4 strings (activity text) to `packages/i18n/src/locales/en/git-sync.json`

**Checkpoint**: US4 functional independently on top of US1–US3.

---

## Phase 7: User Story 5 - PR summary comment (Priority: P2)

**Goal**: Exactly one debounced, privacy-filtered summary comment per referenced PR, edited in place.

**Independent Test**: Open a PR referencing two items: one comment; change an item's state: same comment edited within 5 s; setting off: nothing posted.

### Tests for User Story 5

- [X] T072 [P] [US5] Unit tests for comment rendering and privacy filter (public repo, unlinked-project items, `public_repo_comment_detail`, `<details>` above 10 items, fingerprint) in `apps/api/plane/tests/unit/git_sync/test_comments.py`
- [X] T073 [P] [US5] Unit tests for upsert task (single comment, edit not repost on dropped reference, debounce latest-token, setting off, personal connection consent, rate limiter) in `apps/api/plane/tests/unit/git_sync/test_comment_task.py`

### Implementation for User Story 5

- [X] T074 [P] [US5] Implement `apps/api/plane/git_sync/comments.py` (rendering + privacy filtering) (depends on T072)
- [X] T075 [US5] Implement adapter `upsert_comment` for GitHub/GHES/GitLab in `apps/api/plane/git_sync/providers/github.py` and `gitlab.py` (depends on T024, T025)
- [X] T076 [US5] Implement `apps/api/plane/bgtasks/git_sync_comment_task.py` (5 s countdown + Redis latest-token debounce, upsert via `PullRequestComment`, status surfaced when connection unusable) (depends on T073, T074, T075)
- [X] T077 [US5] Schedule comment upsert from webhook processing and from Plane-side changes to referenced items (state/title/priority/assignee) via signal hooks in `apps/api/plane/bgtasks/git_sync_webhook_task.py` and `apps/api/plane/git_sync/signals.py` (depends on T076)
- [X] T078 [P] [US5] Workspace settings toggles (comments on/off, public detail, default mappings) UI in `apps/web/components/git-sync/workspace-settings-form.tsx`, mounted on the workspace Git Sync page `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/git-sync/page.tsx` (depends on T031)
- [X] T079 [US5] Add US5 strings to `packages/i18n/src/locales/en/git-sync.json`

**Checkpoint**: US5 works independently.

---

## Phase 8: User Story 6 - Create branch / draft PR from a work item (Priority: P2)

**Goal**: Editors create `<identifier>-<slug>` branches and draft PRs from the item via the link's connection.

**Independent Test**: Click Create branch on WEB-123: branch `web-123-fix-login-redirect` exists on mock provider and shows in panel; second click → 409 message; viewer cannot see actions.

### Tests for User Story 6

- [X] T080 [P] [US6] Unit tests for branch-name slugification and `create_branch`/`create_pull_request` behavior (exists → 409, repo choice, personal connection without consent → message naming owner) in `apps/api/plane/tests/unit/git_sync/test_actions.py`
- [X] T081 [P] [US6] Contract tests for `POST .../issues/{iid}/git-sync/branch/` and `/pull-request/` permissions (edit rights required) in `apps/api/plane/tests/contract/git_sync/test_actions_api.py`

### Implementation for User Story 6

- [X] T082 [P] [US6] Implement `create_branch` and `create_pull_request` in adapters `apps/api/plane/git_sync/providers/github.py` and `gitlab.py` (depends on T024, T025)
- [X] T083 [US6] Implement `apps/api/plane/git_sync/actions.py` (name builder, default-branch lookup, consent check per FR-025, persist branch/PR + reference immediately) (depends on T080, T082)
- [X] T084 [US6] Action views and URLs in `apps/api/plane/app/views/git_sync/actions.py` (depends on T083, T027)
- [X] T085 [P] [US6] Create-branch / open-draft-PR modal with repository selector in `apps/web/components/git-sync/create-branch-modal.tsx` and action buttons in the development panel (depends on T062)
- [X] T086 [US6] Add US6 strings to `packages/i18n/src/locales/en/git-sync.json`

**Checkpoint**: US6 works independently.

---

## Phase 9: User Story 9 - Legacy GitHub migration (Priority: P2)

**Goal**: One-shot, idempotent, lossless conversion of legacy GitHub integration data on first load of settings; legacy page read-only with banner.

**Independent Test**: Seed legacy data; first GET of settings creates connections/repositories/links; second/concurrent call creates no duplicates; legacy tables unchanged.

### Tests for User Story 9

- [X] T087 [P] [US9] Unit tests for legacy migration (every repo/link converted, run twice and concurrently idempotent, legacy rows untouched, credentials re-encrypted and never displayed, shared `Repository` reused across workspaces, unsupported credential shape → `needs_reauth`) in `apps/api/plane/tests/unit/git_sync/test_legacy_migration.py`

### Implementation for User Story 9

- [X] T088 [US9] Inspect legacy models in `apps/api/plane/db/models/integration/` (`GithubRepository`, `GithubRepositorySync`, `WorkspaceIntegration`) and legacy `credentials` format; record findings as a comment atop `apps/api/plane/git_sync/legacy_migration.py`
- [X] T089 [US9] Implement `migrate_workspace(workspace)` with lock (`select_for_update`/advisory) and `legacy_migrated_at` marker in `apps/api/plane/git_sync/legacy_migration.py` (depends on T087, T088)
- [X] T090 [US9] Trigger migration from first `GET .../git-sync/settings/` in `apps/api/plane/app/views/git_sync/settings.py` (depends on T089, T029)
- [X] T091 [US9] Make legacy GitHub integration views read-only (405 on writes) in `apps/api/plane/app/views/integration/` (locate legacy GitHub views) (depends on T089)
  - _Implementation note: this codebase has no legacy GitHub HTTP views (only the `integration` models), so there is nothing to make read-only server-side; the legacy page is read-only via the web banner (T092)._
- [X] T092 [P] [US9] Read-only banner on the legacy GitHub integration page linking to Git Sync in `apps/web/` (locate the legacy integration settings component) and migration notice on the Git Sync page
- [X] T093 [US9] Add US9 strings to `packages/i18n/src/locales/en/git-sync.json`

**Checkpoint**: US9 works independently.

---

## Phase 10: User Story 7 - Personal account connection (Priority: P3)

**Goal**: Members connect GitHub/GitLab via OAuth for attribution; owners control workspace use.

**Independent Test**: Complete OAuth (mocked), see connection owned by the member; PR merged by that account attributes to them; removing it marks links `needs_reauth`.

### Tests for User Story 7

- [X] T094 [P] [US7] Contract tests for OAuth start/callback (state check, tampered state rejected), `allow-workspace-use` toggle (owner only), owner-only delete, cleanup on leaving workspace, links → `needs_reauth` on removal in `apps/api/plane/tests/contract/git_sync/test_personal_connections.py`

### Implementation for User Story 7

- [X] T095 [US7] Implement OAuth exchange/refresh for GitHub and GitLab in adapters and `apps/api/plane/git_sync/oauth.py` (uses T030 instance config) (depends on T024, T025)
- [X] T096 [US7] OAuth start/callback views `GET /users/me/git-sync/connections/oauth/{provider}/` and callback, plus `allow-workspace-use` endpoint, in `apps/api/plane/app/views/git_sync/personal_connections.py` and URLs (depends on T094, T095)
- [X] T097 [US7] Cascade on connection removal / member leaving workspace (links → `needs_reauth`, stop write-back) in `apps/api/plane/git_sync/connections.py` and the workspace-member removal path (depends on T096)
- [X] T098 [P] [US7] Profile → Connections page with consent toggle in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/account/connections/page.tsx` (adapt to existing profile settings route layout) and `apps/web/components/git-sync/personal-connection-card.tsx`
- [X] T099 [US7] Add US7 strings to `packages/i18n/src/locales/en/git-sync.json`

**Checkpoint**: US7 works independently.

---

## Phase 11: User Story 8 - Sync log and replay (Priority: P3)

**Goal**: Admins view a redacted 30-day log of inbound and outbound traffic and idempotently replay deliveries.

**Independent Test**: Trigger an event and Test connection, see both in the log with redacted headers; replay is idempotent; project admin sees only own links; entries older than 30 days gone.

### Tests for User Story 8

- [X] T100 [P] [US8] Contract tests for log list/filters and replay (workspace admin all, project admin own links only, replay creates child delivery without duplicate effects) in `apps/api/plane/tests/contract/git_sync/test_sync_log_api.py`
- [X] T101 [P] [US8] Unit tests for retention cleanup (30-day log, 90-day orphan commits) in `apps/api/plane/tests/unit/git_sync/test_cleanup.py`

### Implementation for User Story 8

- [X] T102 [US8] Log list view (filters: direction, connection, repository, result, date) and replay view in `apps/api/plane/app/views/git_sync/sync_log.py` + URLs; replay reuses `git_sync_webhook_task` path with `EventDelivery.replay_of` (depends on T059, T027)
- [X] T103 [US8] Retention task `apps/api/plane/bgtasks/git_sync_cleanup_task.py` (batched hard deletes) and beat schedule in `apps/api/plane/celery.py`; track `Repository.last_linked_at` on unlink (depends on T101)
- [X] T104 [P] [US8] Sync log viewer with replay button in `apps/web/components/git-sync/sync-log-viewer.tsx` and tab on the workspace Git Sync page; project-scoped view on the project page
- [X] T105 [US8] Add US8 strings to `packages/i18n/src/locales/en/git-sync.json`

**Checkpoint**: All user stories independently functional.

---

## Phase 12: Polish & Cross-Cutting Concerns

- [X] T106 [P] Public API: read-only development endpoint and links list/create in `apps/api/plane/api/views/git_sync.py`, `apps/api/plane/api/serializers/git_sync.py`, `apps/api/plane/api/urls/git_sync.py` (register in `api/urls/__init__.py`, add `openapi` decorators) with tests in `apps/api/plane/tests/contract/git_sync/test_public_api.py` (FR-031)
- [X] T107 [P] Metrics task (connections per workspace, linked repos, % PRs with references, automation transitions, event→panel latency, comment edits per PR) in `apps/api/plane/bgtasks/git_sync_metrics_task.py` using existing telemetry utilities (FR-035)
- [X] T108 [P] Cross-user leak tests (SC-011: no cross-workspace/project info in panel, comments, logs) in `apps/api/plane/tests/contract/git_sync/test_isolation.py`
- [X] T109 Translate the `git-sync` namespace into all other locales using the `translate` skill and run `pnpm --filter=@plane/i18n sync:check`
- [X] T110 Error-handling pass: all logged errors include connection id and omit payloads/credentials (FR-030) across `apps/api/plane/git_sync/` and `apps/api/plane/bgtasks/git_sync_*`
- [X] T111 Verify the COPYRIGHT header on every new `.py`/`.ts`/`.tsx` file
- [X] T112 Run quality gates: `pnpm check`, `cd apps/api && uv run ruff check .`, and the backend suite `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests -k git_sync`
- [X] T113 Run the end-to-end steps in `specs/001-git-sync-integration/quickstart.md` and confirm migrations lockfile consistency
  - _Implementation note: no live GitHub/GitLab instance is available here; the flow is covered by the mocked contract/unit suites (309 tests passing) and `makemigrations --check` reports no drift._

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** blocks all stories → **US1 (3), US2 (4), US3 (5)** (P1) → **US4 (6), US5 (7), US6 (8), US9 (9)** (P2) → **US7 (10), US8 (11)** (P3) → **Polish (12)**.

### User Story Dependencies

- **US1**: after Foundational; no story dependencies (MVP).
- **US2**: after Foundational; needs a connection to exist for end-to-end use (testable with fixtures).
- **US3**: after Foundational; needs links for events (testable with fixtures); US2 for UI usage.
- **US4**: builds on US3 task (T059).
- **US5**: builds on US3 task (T059) and adapters.
- **US6**: builds on US2 links and US3 panel (T062 for UI).
- **US9**: after Foundational + settings endpoint (T029); independent of US1–US6.
- **US7**: after Foundational; feeds US4 attribution (T066 already supports it).
- **US8**: replay depends on US3 webhook task (T059).

### Within Each Story

Tests first (must fail) → models/domain → services → views → frontend → i18n.

### Parallel Opportunities

- Setup T002–T005 in parallel; Foundational model tasks T009–T017 in parallel; tests T006–T008 in parallel; adapters T024/T025 in parallel.
- After Foundational, US1, US2, US3, and US9 can proceed in parallel with separate developers (shared files: `app/serializers/git_sync.py` and `app/urls/git_sync.py` — coordinate merges).
- Within a story, all `[P]` test tasks and frontend tasks can run together.

### Parallel Example: Foundational models

```text
Task: "Implement Connection model in apps/api/plane/db/models/git_sync/connection.py"        (T009)
Task: "Implement Repository model in apps/api/plane/db/models/git_sync/repository.py"        (T010)
Task: "Implement RepositoryLink in apps/api/plane/db/models/git_sync/repository_link.py"     (T011)
Task: "Implement PullRequest/Branch/Commit in .../git_sync/provider_objects.py"              (T012)
```

### Parallel Example: User Story 3 tests

```text
Task: "Unit tests for reference extraction in .../unit/git_sync/test_references.py"          (T053)
Task: "Contract tests for webhook endpoints in .../contract/git_sync/test_webhooks.py"       (T054)
Task: "Contract tests for development endpoint in .../contract/git_sync/test_development_api.py" (T056)
```

---

## Implementation Strategy

### MVP First

1. Phase 1 Setup → Phase 2 Foundational.
2. Phase 3 (US1): connections. **Stop and validate** against its Independent Test.
3. Add US2 + US3 to deliver the core value (link repos, see development data) — the P1 release slice.

### Incremental Delivery

1. Foundation → US1 → US2 → US3 (P1 slice).
2. US4 (automation), US5 (comments), US6 (actions), US9 (legacy migration; required before legacy removal) — P2.
3. US7 (personal accounts), US8 (sync log) — P3.
4. Polish: public API, metrics, isolation tests, locales, quality gates.

### Notes

- Never edit `apps/api/migrations_lockfile.txt` by hand; regenerate with `makemigrations`.
- No new third-party dependencies; all provider traffic goes through `plane/git_sync/http.py`.
- Commit after each task or logical group; stop at any checkpoint to validate independently.
