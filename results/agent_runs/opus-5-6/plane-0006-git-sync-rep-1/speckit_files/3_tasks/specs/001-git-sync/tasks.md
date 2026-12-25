---

description: "Task list for Git Sync: GitHub and GitLab development integration"
---

# Tasks: Git Sync — GitHub & GitLab Development Integration

**Input**: Design documents from `/specs/001-git-sync/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. `AGENTS.md` requires unit tests for every feature and plan.md makes this a gate. Backend tests use pytest; frontend logic is tested with Vitest in `packages/services`. `apps/web` and `apps/admin` have no test runner, so their screens are checked by hand with quickstart.md.

**Organization**: Tasks are grouped by user story, in priority order. The P2 stories follow the delivery order in plan.md (US5, US6, US9, US7).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel with the neighbouring [P] tasks (different files, no dependency on an unfinished task)
- **[Story]**: the user story the task belongs to
- R1–R15 and F1–F14 refer to sections and findings in research.md; FR and SC numbers refer to spec.md

## Conventions for every task

- **Path shorthand**: `API/` = `apps/api/plane/`, `WEB/` = `apps/web/`, `WS/` = `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/`. All other paths start at the repository root.
- **Field rules**: data-model.md is the source for field constraints. "Fields per data-model.md" followed by `Entity.field` names means: implement each named field exactly as defined there.
- **Tests first**: write a story's test tasks before its implementation tasks and see them fail. Tests make no outside calls; they use the fake provider from T013. Mark tests `unit` or `contract`.
- **New app endpoints**: add the route to `API/app/urls/git_sync.py` and export the view from `API/app/views/__init__.py`. Check roles with `allow_permission` or `ProjectAdminPermission` on the method itself, filter by workspace, and return 404 when the feature is off (except `settings/`).
- **Provider calls** go only through `API/git_sync/http.py`, and only after `resolve_link_connection` or the matching connection check in `API/git_sync/access.py`.
- **New `.py`, `.ts` and `.tsx` files** start with the `COPYRIGHT.txt` header.
- **Strings**: no hard-coded text in new `apps/web` screens (`apps/admin` has no translations). Each story's translation task adds its keys to every locale, because CI fails when locales differ.

---

## Phase 1: Setup

**Purpose**: Empty structure that later tasks fill in

- [ ] T001 Create the packages `API/git_sync/`, `API/git_sync/providers/`, `API/db/models/git_sync/`, `API/app/views/git_sync/`, `API/app/serializers/git_sync/`, `API/tests/unit/git_sync/` (each with `__init__.py`), and `API/app/urls/git_sync.py` with an empty `urlpatterns` included from `API/app/urls/__init__.py`
- [ ] T002 [P] Create `packages/types/src/git-sync/index.ts` and `packages/services/src/git-sync/index.ts`, exported from `packages/types/src/index.ts` and `packages/services/src/index.ts`
- [ ] T003 [P] Add the `git-sync` namespace to `packages/i18n/src/constants/namespaces.ts` and create `packages/i18n/src/locales/<lang>/git-sync.json` with identical starter keys (feature name, statuses, common errors) in every locale, using the `translate` skill

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Data model, outbound security, usability check, feature switch, bot and log writing

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Data model

All 22 tables go into one migration, so that later stories do not compete for the migration lockfile.

- [ ] T004 [P] Create `GitConnection`, `GitConnectionCredential`, `GitRepositoryGrant` and `GitPrivateHost` in `API/db/models/git_sync/connection.py`, with their unique constraints and states. Fields per data-model.md: `GitConnection.workspace`, `GitConnection.provider`, `GitConnection.kind`, `GitConnection.owner`, `GitConnection.base_url`, `GitConnection.account_id`, `GitConnection.installation_id`, `GitConnection.ca_bundle`, `GitConnection.repository_scope`, `GitConnection.webhook_mode`, `GitConnection.status`, `GitConnection.failure_count`, `GitConnection.legacy_id`, `GitConnectionCredential.connection`, `GitConnectionCredential.secret_data`, `GitConnectionCredential.webhook_secret`, `GitRepositoryGrant.connection`, `GitRepositoryGrant.provider_repository_id`, `GitPrivateHost.host`, `GitPrivateHost.port`, `GitPrivateHost.status`, `GitPrivateHost.networks`
- [ ] T005 [P] Create `GitSyncWorkspaceSettings` and `GitSyncProjectSettings` in `API/db/models/git_sync/settings.py`. Fields per data-model.md: `GitSyncWorkspaceSettings.workspace`, `GitSyncWorkspaceSettings.is_enabled`, `GitSyncWorkspaceSettings.pr_comments_enabled`, `GitSyncProjectSettings.project`, `GitSyncProjectSettings.show_draft_prs`
- [ ] T006 [P] Create `GitRepository`, `GitRepositoryLink` and `GitLinkStateMapping` in `API/db/models/git_sync/repository.py`. Fields per data-model.md: `GitRepository.workspace`, `GitRepository.base_url`, `GitRepository.provider_repository_id`, `GitRepository.full_path`, `GitRepository.visibility`, `GitRepositoryLink.project`, `GitRepositoryLink.repository`, `GitRepositoryLink.connection`, `GitRepositoryLink.automation_enabled`, `GitRepositoryLink.comments_enabled`, `GitRepositoryLink.public_details_enabled`, `GitRepositoryLink.outside_contributor_automation`, `GitLinkStateMapping.link`, `GitLinkStateMapping.trigger`, `GitLinkStateMapping.state`
- [ ] T007 [P] Create `GitPullRequest`, `GitBranch`, `GitCommit`, `GitWorkItemReference`, `GitStateTransition` and `GitPullRequestComment` in `API/db/models/git_sync/activity.py`. Fields per data-model.md: `GitPullRequest.repository`, `GitPullRequest.number`, `GitPullRequest.author`, `GitPullRequest.state`, `GitPullRequest.ci_status`, `GitPullRequest.provider_updated_at`, `GitBranch.repository`, `GitBranch.name`, `GitCommit.repository`, `GitCommit.sha`, `GitCommit.message`, `GitCommit.pusher`, `GitWorkItemReference.issue`, `GitWorkItemReference.pull_request`, `GitWorkItemReference.branch`, `GitWorkItemReference.commit`, `GitWorkItemReference.sources`, `GitStateTransition.issue`, `GitStateTransition.cause`, `GitStateTransition.credit_basis`, `GitStateTransition.result`, `GitStateTransition.delivery`, `GitPullRequestComment.pull_request`, `GitPullRequestComment.connection`
- [ ] T008 [P] Create `GitProviderAccount` and `GitAccountMatch` in `API/db/models/git_sync/people.py`. Fields per data-model.md: `GitProviderAccount.workspace`, `GitProviderAccount.base_url`, `GitProviderAccount.provider_account_id`, `GitProviderAccount.email`, `GitProviderAccount.fetched_at`, `GitAccountMatch.account`, `GitAccountMatch.member`
- [ ] T009 [P] Create `GitEventDelivery`, `GitDeliveryOutcome` and `GitApiCallLog` in `API/db/models/git_sync/log.py`. Fields per data-model.md: `GitEventDelivery.connection`, `GitEventDelivery.repository`, `GitEventDelivery.delivery_key`, `GitEventDelivery.status`, `GitApiCallLog.repository`, `GitApiCallLog.purpose`, `GitApiCallLog.response_body`, `GitApiCallLog.private_to`
- [ ] T010 [P] Create `GitIssueMirror` and `GitLegacyMigration` in `API/db/models/git_sync/legacy.py`, and check that `legacy_id` on connections and links supports repeatable migration. Fields per data-model.md: `GitIssueMirror.comments`, `GitIssueMirror.legacy_id`, `GitLegacyMigration.workspace`, `GitLegacyMigration.status`, `GitRepositoryLink.legacy_id`
- [ ] T011 [P] Add `source_metadata` to `IssueActivity` in `API/db/models/issue.py` and `GIT_SYNC` to `BotTypeEnum` in `API/db/models/user.py`. Fields per data-model.md ("Changes to existing models"): `IssueActivity.source_metadata`, `BotTypeEnum.GIT_SYNC`
- [ ] T012 Export all new models from `API/db/models/git_sync/__init__.py` and `API/db/models/__init__.py`, then run `cd apps/api && uv run python manage.py makemigrations db -n git_sync`. Commit the generated file in `API/db/migrations/` with `apps/api/migrations_lockfile.txt`; confirm it is additive only (depends on T004–T011)
- [ ] T013 Create a scriptable fake GitHub and GitLab in `API/tests/git_sync_fakes.py` (replaces the transport below `http.py`, records every request, can return redirects, pagination, 401, 429 and changing DNS answers), add Git Sync factories to `API/tests/factories.py`, and expose fixtures from `API/tests/conftest.py`
- [ ] T014 [P] Test the unique constraints, the reference check constraint, soft-delete conditions, and that `GitStateTransition` stays unique after soft deletion, in `API/tests/unit/git_sync/test_git_sync_models.py`

### Outbound security and secrets

- [ ] T015 [P] Test strict encryption (save fails when encryption fails, unreadable secrets raise) and masking of headers, URLs, nested JSON, errors and known secret values in `API/tests/unit/git_sync/test_git_sync_secrets.py`
- [ ] T016 [P] Test the address policy in `API/tests/unit/git_sync/test_git_sync_address_policy.py`: every never-allowed range and metadata address in R2, IPv4-mapped IPv6, each backing service's address and port, private addresses on Cloud, unapproved and approved host and port, revoked approval, and DNS that changes to another private address
- [ ] T017 [P] Test the HTTP client in `API/tests/unit/git_sync/test_git_sync_http.py`: refuses absolute URLs, follows only same-origin GET redirects (at most 3), refuses pagination to another origin, custom CA, HTTP refused on Cloud, 5 MB cap, 30 s total, rate limit, `Retry-After`, at most 5 attempts, and a masked log row for each call
- [ ] T018 Add optional `address_policy` and `verify` arguments to `pinned_fetch` and its helpers in `API/utils/url_security.py`; defaults must keep current behaviour. When a policy is given it replaces the built-in block check and must pass for every resolved address. Add cases to `API/tests/unit/bg_tasks/test_url_security.py` and keep `test_ssrf_advisories.py` passing
- [ ] T019 [P] Implement `encrypt_secret`, `decrypt_secret`, `SecretUnreadable` and a cached derived key in `API/git_sync/secrets.py` (R3)
- [ ] T020 [P] Implement masking in `API/git_sync/masking.py` per FR-048: header names stay, credential values go, including any value equal to one of the connection's own secrets
- [ ] T021 Implement `API/git_sync/address_policy.py` per R2: never-allowed list, backing services read from settings, private addresses checked against approved `GitPrivateHost` rows on each request, and creation of a pending request when a private host is not approved (none for never-allowed addresses). Resolved addresses are stored per data-model.md `GitPrivateHost.resolved_addresses` (depends on T012)
- [ ] T022 Implement `API/git_sync/http.py` on top of `pinned_fetch` per R2, with a Redis token bucket of 50 requests/s per connection, and write a masked `GitApiCallLog` row per attempt; never record bodies for purpose `auth` (depends on T018, T019, T020, T021)

### Usability check, feature switch, bot and settings

- [ ] T023 [P] Test `resolve_link_connection` in `API/tests/unit/git_sync/test_git_sync_access.py` for every condition in R6: feature off, archived project, other workspace, `removing` connection, narrowed scope, missing grant, and personal-owner deactivated, removed or demoted to guest
- [ ] T024 Implement `is_git_sync_enabled`, `resolve_link_connection` and `offered_repositories` in `API/git_sync/access.py` per R6 and R15, computed at each use and never cached (depends on T012)
- [ ] T025 [P] Extract the rule used by the item PATCH endpoint into `user_can_edit_issue(user, issue)` in `API/app/permissions/base.py` without changing current behaviour, and test admin, member, guest, creator and workspace-admin cases in `API/tests/unit/git_sync/test_git_sync_edit_rule.py`
- [ ] T026 Implement `API/git_sync/bot.py` (R11: create the per-workspace bot, add and deactivate project membership as Member), refuse this bot type in `API/api/middleware/api_authentication.py`, and test both, including that sign-in is refused, in `API/tests/unit/git_sync/test_git_sync_bot.py` (depends on T012)
- [ ] T027 Add the `GIT_SYNC_*` keys listed in data-model.md under `InstanceConfiguration` to `API/utils/instance_config_variables/core.py`. In `API/license/api/serializers/configuration.py` return only `is_set` for the encrypted ones, and in `API/license/api/views/configuration.py` return 400 when encryption yields an empty value. Test GET, PATCH and the cached response in `API/tests/contract/app/test_git_sync_instance_config_app.py`
- [ ] T028 Add the instance endpoint `PATCH /api/instances/git-sync/workspaces/{id}/` in `API/license/api/views/git_sync.py` and `API/license/urls.py`, and `GET`/`PATCH …/git-sync/settings/` in `API/app/views/git_sync/settings.py`, per contracts/app-api.md; test roles and edition defaults in `API/tests/contract/app/test_git_sync_settings_app.py` (depends on T024)
- [ ] T029 Create `API/bgtasks/git_sync_maintenance_task.py` with a daily hard delete of deliveries and call logs older than 30 days (FR-051); register it in `CELERY_IMPORTS` in `API/settings/common.py` and in the beat schedule in `API/celery.py`; test the cut-off in `API/tests/unit/bg_tasks/test_git_sync_maintenance_task.py` (depends on T012)
- [ ] T030 Create the base MobX store in `WEB/store/git-sync/` (feature settings only), register it in `WEB/store/root.store.ts`, and add `WEB/hooks/store/use-git-sync.ts`, with the API client in `packages/services/src/git-sync/git-sync.service.ts` and settings types in `packages/types/src/git-sync/index.ts` (depends on T002, T028)

**Checkpoint**: Outbound rules, secrets and access checks are tested. User stories can begin.

---

## Phase 3: User Story 1 - Connect a code host (Priority: P1) 🎯 MVP

**Goal**: A workspace admin connects github.com, GHES, gitlab.com or a self-managed GitLab, tests it and saves it. An instance admin approves private hosts inside Plane.

**Independent Test**: Connect each host type, test it with good and bad settings, check the status shown, and confirm no credential can be read back (quickstart scenarios 1–5).

### Tests for User Story 1

- [ ] T031 [P] [US1] Test version, account and group checks, App JWT and installation tokens, webhook registration and token refresh for both adapters in `API/tests/unit/git_sync/test_git_sync_providers.py`
- [ ] T032 [P] [US1] Contract tests for connection list, create, detail, update, delete, test, webhook secret and grants in `API/tests/contract/app/test_git_sync_connections_app.py`: roles, no secret in any response, secret shown once, `repository_scope` required, `CREDENTIALS_REQUIRED`, private keys refused in the CA bundle, no overrides when testing a saved connection, 10 tests/minute
- [ ] T033 [P] [US1] Contract tests for private hosts in `API/tests/contract/app/test_git_sync_private_hosts_app.py`: nothing sent before approval, `can_approve`, approval effective at once, revocation, `networks` limited to private ranges, `ADDRESS_NOT_ALLOWED` creates no request, 404 on Cloud
- [ ] T034 [P] [US1] Contract tests for the installation flow in `API/tests/contract/app/test_git_sync_installation_app.py`: state expired, reused, or from another user or session; spoofed `installation_id`; non-admin collaborator; provider error; callback query absent from the request log

### Implementation for User Story 1

- [ ] T035 [US1] Check items 1 and 5 of "Confirm early against live providers" in quickstart.md (membership endpoint with an App user token; `PATCH /app/hook/config` on the oldest supported GHES) and record the results under R5 in `specs/001-git-sync/research.md`. If no live provider is available, record them as unverified and implement the R5 fallback as well
- [ ] T036 [US1] Define the provider interface, normalized data types and error types (including "needs re-authorizing") in `API/git_sync/providers/base.py`
- [ ] T037 [P] [US1] Implement GitHub authentication, fixed checks, installations and App webhook configuration in `API/git_sync/providers/github.py` (R5; depends on T036)
- [ ] T038 [P] [US1] Implement GitLab authentication, fixed checks and group webhook registration in `API/git_sync/providers/gitlab.py` (R5; depends on T036)
- [ ] T039 [US1] Implement `API/git_sync/connections.py`: base URL normalization, CA bundle validation, create, update, webhook secret generation, webhook mode selection, and status changes. Store tokens per data-model.md `GitConnectionCredential.expires_at` and `GitConnectionCredential.scopes`, refreshing OAuth tokens under a row lock; record health per data-model.md `GitConnection.status_reason` and `GitConnection.last_success_at` (depends on T037, T038)
- [ ] T040 [US1] Implement the connection, test, webhook-secret and grants endpoints from contracts/app-api.md in `API/app/views/git_sync/connection.py` with `API/app/serializers/git_sync/connection.py`; no serializer may reference `GitConnectionCredential`
- [ ] T041 [US1] Implement removal: mark `removing`, stop all use at once, then in `API/bgtasks/git_sync_maintenance_task.py` try to remove webhooks and revoke authorization, and delete the credentials even if those attempts fail (FR-013); test it in `API/tests/unit/bg_tasks/test_git_sync_maintenance_task.py`
- [ ] T042 [US1] Implement the workspace approval endpoint in `API/app/views/git_sync/private_host.py` and the instance list and update endpoints in `API/license/api/views/git_sync.py` with `API/license/api/serializers/git_sync.py`, recording who approved or revoked and when
- [ ] T043 [US1] Implement session-bound single-use state, PKCE and installation ownership checks in `API/git_sync/authorization.py`, with the `authorize/`, `callback/` and `pending/` endpoints in `API/app/views/git_sync/authorization.py` (R5, FR-010, FR-015). Revoke the user token afterwards and redirect only to fixed settings pages
- [ ] T044 [US1] Redact the query string of Git Sync callback paths in `RequestLoggerMiddleware` in `API/middleware/logger.py`, with a test in `API/tests/unit/middleware/test_logger.py` (F5)
- [ ] T045 [US1] Add connection, test, private-host and authorization types and client methods in `packages/types/src/git-sync/connection.ts` and `packages/services/src/git-sync/`, with a tested base URL and error-code helper in `packages/services/src/git-sync/helpers.ts` and `helpers.test.ts`; extend `WEB/store/git-sync/`
- [ ] T046 [US1] Add the `git-sync` workspace settings entry (admins and members) in `packages/types/src/settings.ts`, `packages/constants/src/settings/workspace.ts` and `WEB/components/settings/workspace/sidebar/item-icon.tsx`; add the route in `WEB/app/routes/core.ts` with `WS/(workspace)/git-sync/page.tsx` and `header.tsx`
- [ ] T047 [US1] Build the connection list, create and edit form, test results as inert text, one-time secret display, scope choice with its explanation, repository selection, private-host approval prompt and removal dialog in `WEB/components/git-sync/connections/`. Members see the read-only list (FR-012)
- [ ] T048 [P] [US1] Build the instance settings page (App and OAuth credentials, private-host requests and approvals, per-workspace switch) in `apps/admin/app/(all)/(dashboard)/git-sync/`, with its route in `apps/admin/app/routes.ts`, its menu entry in `apps/admin/hooks/use-sidebar-menu/core.ts`, and its title in `apps/admin/components/common/header/core.ts`
- [ ] T049 [US1] Add this story's web strings to `packages/i18n/src/locales/<lang>/git-sync.json` in every locale with the `translate` skill and run `pnpm --filter=@plane/i18n check:sync`

**Checkpoint**: All four host types can be connected and tested; private hosts need approval; no secret can be read back.

---

## Phase 4: User Story 2 - Link repositories to a project (Priority: P1)

**Goal**: A project admin browses a connection's repositories and links them to their project.

**Independent Test**: Link one repository to two projects, unlink one, and confirm that `resolve_link_connection` still accepts the other. Event delivery to both is confirmed once US3 is in place.

### Tests for User Story 2

- [ ] T050 [P] [US2] Contract tests for repository listing and links in `API/tests/contract/app/test_git_sync_links_app.py`: roles, *selected* scope, identical 404 `REPOSITORY_NOT_AVAILABLE` for all four causes, `ALREADY_LINKED`, several projects, `is_incomplete`, unlink keeps references, connection replacement follows create rules
- [ ] T051 [P] [US2] Test repository webhook registration, removal with the last link through a connection, manual fallback, and bot membership on first and last link in `API/tests/unit/git_sync/test_git_sync_links.py`

### Implementation for User Story 2

- [ ] T052 [US2] Add repository listing, search, lookup by id, visibility and repository webhook methods to `API/git_sync/providers/base.py`, `github.py` and `gitlab.py`
- [ ] T053 [US2] Implement `API/git_sync/links.py`: confirm the repository through the chosen connection, take all details from the provider, and create, update and unlink. Record state per data-model.md `GitRepository.unlinked_at`, `GitRepository.visibility_checked_at` and `GitRepositoryLink.provider_webhook_id`; add and remove the bot (depends on T052)
- [ ] T054 [US2] Implement the project repository listing, links and project settings endpoints in `API/app/views/git_sync/link.py` with `API/app/serializers/git_sync/link.py`; responses include `status` and `broken_mappings`
- [ ] T055 [US2] Add repository and link types and client methods in `packages/types/src/git-sync/link.ts` and `packages/services/src/git-sync/`, and extend `WEB/store/git-sync/`
- [ ] T056 [US2] Add the `git-sync` project settings entry in `packages/types/src/settings.ts`, `packages/constants/src/settings/project.ts` and `WEB/components/settings/project/sidebar/item-icon.tsx`, the route in `WEB/app/routes/core.ts`, the page in `WS/projects/[projectId]/git-sync/`, and the repository picker and link list (needs-connection state, manual webhook instructions, unlink dialog) in `WEB/components/git-sync/links/`
- [ ] T057 [US2] When a connection's scope is narrowed, list the links that will stop working before saving, in `WEB/components/git-sync/connections/` (R6)
- [ ] T058 [US2] Add this story's strings to `packages/i18n/src/locales/<lang>/git-sync.json` in every locale with the `translate` skill and run `pnpm --filter=@plane/i18n check:sync`

**Checkpoint**: Repositories can be linked to any number of projects, and refusals reveal nothing.

---

## Phase 5: User Story 3 - See development activity on a work item (Priority: P1)

**Goal**: Branches, PRs and commits that mention an item appear in its Development panel within seconds.

**Independent Test**: Push a branch and commit and open a PR that mention an item; check the panel as a member, a restricted guest and a non-member (quickstart scenarios 6, 15 and 19).

**Note**: The rule that outside contributors' identifiers resolve only in linked projects (FR-027, R8) ships here, not in US5. Otherwise an early release would record contributor mentions of unlinked projects.

### Tests for User Story 3

- [ ] T059 [P] [US3] Contract tests for both webhook addresses in `API/tests/contract/app/test_git_sync_webhooks_app.py`: every response in contracts/webhooks.md, identical 401 bodies, empty and unreadable secrets, no throttle, duplicate per connection, nothing stored before authentication, no provider call in the request, 413 when `FILE_SIZE_LIMIT` is above and at 5 MB
- [ ] T060 [P] [US3] Test references in `API/tests/unit/git_sync/test_git_sync_references.py`: letter case, word boundaries, underscores, closing keywords, plain and working mentions, 50 resolved items with the ignored count, 64 KB limit, and linear time on hostile input
- [ ] T061 [P] [US3] Test processing in `API/tests/unit/git_sync/test_git_sync_ingest.py`: PR read back from the provider, out-of-order updates, dropped identifiers, forged repository id, another workspace's identifier, two connections to one repository, GitLab pushes over 20 commits, retries, and an outside contributor's mention of an unlinked project both on the PR and in the later merge push
- [ ] T062 [P] [US3] Contract tests for `GET I/` in `API/tests/contract/app/test_git_sync_development_app.py`: member, restricted guest, non-member, hidden drafts, 20 commits, null `url` for non-http(s) or foreign hosts

### Implementation for User Story 3

- [ ] T063 [US3] Implement signature checks and delivery storage in `API/git_sync/intake.py` and both receivers in `API/app/views/git_sync/webhook.py` with `throttle_classes = []` (R4, contracts/webhooks.md). Check the 5 MB limit before the body is read, taking into account `RequestBodySizeLimitMiddleware` and `APITokenLogMiddleware`, which run first. Mask headers and payload before insert, per data-model.md `GitEventDelivery.headers` and `GitEventDelivery.payload`
- [ ] T064 [US3] Add PR, commit, compare, CI status, PRs-containing-commit and write-access methods, and event normalization for the events in contracts/webhooks.md, to `API/git_sync/providers/base.py`, `github.py` and `gitlab.py`; cache write access for 5 minutes and treat unknown as outside contributor (R8)
- [ ] T065 [P] [US3] Implement identifier and closing-keyword parsing and resolution against `Issue.issue_objects`, for the whole workspace or linked projects only, in `API/git_sync/references.py` (R9)
- [ ] T066 [US3] Implement `API/git_sync/ingest.py`: route only to links made through the authenticating connection, fetch the PR outside the transaction, apply under a row lock, and rewrite references as a set. Stored values per data-model.md `GitPullRequest.author_has_write_access`, `GitPullRequest.ignored_reference_count`, `GitBranch.is_deleted`, `GitCommit.author_name`, `GitWorkItemReference.is_working` and `GitWorkItemReference.is_closing` (R7–R9; depends on T064, T065)
- [ ] T067 [US3] Handle repository rename, move and visibility events, and `installation` and `installation_repositories` events (status changes, needs re-authorizing), in `API/git_sync/ingest.py`
- [ ] T068 [US3] Create `API/bgtasks/git_sync_event_task.py`: claim, process, record a `GitDeliveryOutcome` per project and the delivery latency, retry with backoff at most 5 times, then mark failed; add the job that re-enqueues deliveries pending for over 60 seconds. Register both in `API/settings/common.py` and `API/celery.py` (depends on T063, T066)
- [ ] T069 [US3] Implement the shared read function in `API/git_sync/development.py` and `GET I/` in `API/app/views/git_sync/development.py` with `API/app/serializers/git_sync/development.py`, using `issue_hidden_from_guest`; `can_create` is false and `links` empty until US7
- [ ] T070 [US3] Add development types and client method in `packages/types/src/git-sync/development.ts` and `packages/services/src/git-sync/`, with a tested helper that accepts only http(s) links in `packages/services/src/git-sync/helpers.ts`
- [ ] T071 [US3] Build the Development panel (branches, PRs with state, CI status and Draft label, commits, ignored-reference note) in `WEB/components/git-sync/development/` and add it to `WEB/components/issues/issue-detail/sidebar-sections.tsx`, which the detail page and the peek view both use; refresh by SWR while the item is open so new activity appears without a reload
- [ ] T072 [US3] Add the "show draft PRs" option to the project page in `WEB/components/git-sync/links/`
- [ ] T073 [US3] Add this story's strings to `packages/i18n/src/locales/<lang>/git-sync.json` in every locale with the `translate` skill and run `pnpm --filter=@plane/i18n check:sync`

**Checkpoint**: Real activity appears on items, isolated per workspace and connection.

---

## Phase 6: User Story 4 - Work items move automatically (Priority: P1)

**Goal**: PR events move items according to the project's mapping, credited to the right person.

**Independent Test**: Configure mappings, open and merge a PR, and check the state, the credited person, and that redelivery changes nothing (quickstart scenarios 6–9).

**Note**: The default of ignoring outside contributors' events (FR-035) is enforced here. US5 adds only the option to change it.

### Tests for User Story 4

- [ ] T074 [P] [US4] Test automation in `API/tests/unit/git_sync/test_git_sync_automation.py`: every row of the R10 trigger table, closing fallback to the first Completed state, no move out of Completed, plain mentions, unlinked projects, three projects with different mappings, late events, broken mapping, automation off, PR merge followed by its push, concurrent and repeated processing, outside contributor events ignored but a maintainer's merge applied
- [ ] T075 [P] [US4] Test attribution in `API/tests/unit/git_sync/test_git_sync_attribution.py`: order in FR-038, unverified email, forged commit author, reused login name, inactive member, member who cannot edit, unconfirmed facts on a personal connection, bot fallback
- [ ] T076 [P] [US4] Contract tests for account matches in `API/tests/contract/app/test_git_sync_account_matches_app.py` (roles, 500 limit, members of the workspace only, suggestions never used for credit) and for `state_mappings` in `API/tests/contract/app/test_git_sync_links_app.py` (another project's state, triage state, null)

### Implementation for User Story 4

- [ ] T077 [US4] Add an optional `source` argument to `issue_activity` in `API/bgtasks/issue_activities_task.py` that fills `source_metadata` on the activities it creates; existing callers stay unchanged. Test it in `API/tests/unit/bg_tasks/test_git_sync_activity_source.py`
- [ ] T078 [US4] Implement `API/git_sync/attribution.py`: provider account cache, the four-step order, `user_can_edit_issue` check, and match suggestions (R11)
- [ ] T079 [US4] Implement `API/git_sync/automation.py`: ledger insert, item lock, rule re-check, save, then `issue_activity` and `model_activity` on commit (R10); call it from `API/git_sync/ingest.py` per linked project and add its result to the project's outcome (depends on T077, T078)
- [ ] T080 [US4] Accept `state_mappings` and `automation_enabled` in `API/git_sync/links.py` and `API/app/serializers/git_sync/link.py`
- [ ] T081 [US4] Implement the account-match endpoints in `API/app/views/git_sync/account_match.py` with `API/app/serializers/git_sync/account_match.py`. Fields per data-model.md: `GitAccountMatch.confirmed_by`, `GitAccountMatch.confirmed_at`
- [ ] T082 [US4] Add mapping, account-match and `source_metadata` types and client methods in `packages/types/src/git-sync/`, `packages/types/src/issues/activity/` and `packages/services/src/git-sync/`, with a tested helper that turns `source_metadata` into display parts (`!482`, `#482`, short SHA, safe URL) in `packages/services/src/git-sync/helpers.ts`
- [ ] T083 [US4] Build the state mapping editor with broken-mapping warnings and the automation switch in `WEB/components/git-sync/links/`
- [ ] T084 [US4] Build the account-match table with suggestions and bulk confirm in `WEB/components/git-sync/account-matches/` and add it to `WS/(workspace)/git-sync/page.tsx`
- [ ] T085 [US4] Show the source in `WEB/components/issues/issue-detail/issue-activity/activity/actions/state.tsx` ("moved WEB-123 to Done via !482"), naming the code-host account when the bot made the change
- [ ] T086 [US4] Add this story's strings to `packages/i18n/src/locales/<lang>/git-sync.json` in every locale with the `translate` skill and run `pnpm --filter=@plane/i18n check:sync`

**Checkpoint**: All P1 stories work. This is the first usable release.

---

## Phase 7: User Story 5 - Open-source contributor pull requests (Priority: P2)

**Goal**: Contributor PRs are clearly marked, close items on merge, and can drive automation only if a project admin allows it.

**Independent Test**: From an account without write access, open a fork PR that mentions linked and unlinked items, then merge it as a maintainer (quickstart scenario 10).

### Tests for User Story 5

- [ ] T087 [US5] End-to-end test with the fake provider in `API/tests/contract/app/test_git_sync_contributors_app.py`: fork PR opened, marked ready, closed and merged, with the option off and on; `SEC-4` never recorded, even after the merge push; only a project admin can change the option

### Implementation for User Story 5

- [ ] T088 [US5] Accept `outside_contributor_automation` in `API/app/serializers/git_sync/link.py` and `API/git_sync/links.py`, and honour it in `API/git_sync/automation.py`
- [ ] T089 [US5] Add the option with a warning about bulk moves in `WEB/components/git-sync/links/` and the "Outside contributor" label in `WEB/components/git-sync/development/`
- [ ] T090 [US5] Add this story's strings to `packages/i18n/src/locales/<lang>/git-sync.json` in every locale with the `translate` skill and run `pnpm --filter=@plane/i18n check:sync`

**Checkpoint**: Untrusted contributors can be seen but cannot move items by default.

---

## Phase 8: User Story 6 - Work-item context on the pull request (Priority: P2)

**Goal**: Each PR has one Plane comment that stays current and never reveals more than its audience may see.

**Independent Test**: Open a PR that references two items, edit it, change an item's state, and check that one comment is updated, on a private and on a public repository (quickstart scenarios 11 and 12).

### Tests for User Story 6

- [ ] T091 [P] [US6] Test rendering in `API/tests/unit/git_sync/test_git_sync_comments.py`: each cell of the visibility table in contracts/pr-comment.md, unknown visibility, hostile titles, names and states, names containing `@`, no email address, more than 10 items
- [ ] T092 [P] [US6] Test writes in `API/tests/unit/bg_tasks/test_git_sync_comment_task.py`: every row of the "Writes" table, 5-second combining, serialized writes, unchanged hash, marker recovery, failed deletion, reductions while comments are off, Plane's own comment events ignored

### Implementation for User Story 6

- [ ] T093 [US6] Check items 3 and 4 of "Confirm early against live providers" in quickstart.md (history after delete and repost; code spans) and record the results under R12 in `specs/001-git-sync/research.md`, or record them as unverified if no live provider is available
- [ ] T094 [US6] Add comment create, edit, delete and find-by-marker methods to `API/git_sync/providers/base.py`, `github.py` and `gitlab.py`
- [ ] T095 [US6] Implement the renderer and detail-level comparison in `API/git_sync/comments.py`, with links built from the instance's base URL (R12)
- [ ] T096 [US6] Create `API/bgtasks/git_sync_comment_task.py`: debounced, serialized refresh with a fresh visibility check, writing through the oldest usable link, and the daily sweep of open PRs. Track state per data-model.md `GitPullRequestComment.provider_comment_id`, `GitPullRequestComment.body_hash`, `GitPullRequestComment.detail_level` and `GitPullRequestComment.refresh_requested_at`; register it in `API/settings/common.py` and `API/celery.py` (depends on T094, T095)
- [ ] T097 [US6] Request a refresh from `API/git_sync/ingest.py` (PR and visibility events), at the end of `issue_activity` in `API/bgtasks/issue_activities_task.py` (only for items referenced by a PR), and from link setting changes in `API/git_sync/links.py`
- [ ] T098 [US6] Accept `comments_enabled` and `public_details_enabled` (with `acknowledge_public_details`) in `API/app/serializers/git_sync/link.py`, and make `pr_comments_enabled` in `API/app/views/git_sync/settings.py` take effect; cover both in `API/tests/contract/app/test_git_sync_links_app.py`
- [ ] T099 [US6] Add the workspace comment switch in `WEB/components/git-sync/connections/` and the link's comment and public-details options, with the FR-044 warning and confirmation, in `WEB/components/git-sync/links/`; state in the connection removal dialog that Plane can no longer change its comments
- [ ] T100 [US6] Add this story's strings to `packages/i18n/src/locales/<lang>/git-sync.json` in every locale with the `translate` skill and run `pnpm --filter=@plane/i18n check:sync`

**Checkpoint**: One safe comment per PR on private and public repositories.

---

## Phase 9: User Story 9 - Diagnose problems with the sync log (Priority: P2)

**Goal**: Admins see deliveries and provider calls, and workspace admins can replay a delivery.

**Independent Test**: Cause failed and successful deliveries and calls, inspect them as workspace and project admin, and search everything for the credentials in use (quickstart scenarios 8, 16 and 17).

### Tests for User Story 9

- [ ] T101 [US9] Contract tests in `API/tests/contract/app/test_git_sync_log_app.py`: roles, `private_to` entries, project views limited to linked repositories through the same connection, other projects' outcomes and `comment` bodies withheld, masking, replay by workspace admin only, replay with current links and no second effect (SC-005)

### Implementation for User Story 9

- [ ] T102 [US9] Implement workspace and project log queries and replay in `API/git_sync/log.py`. A replay is a new delivery per data-model.md `GitEventDelivery.replay_of` and applies only to that workspace
- [ ] T103 [US9] Implement the paginated delivery, API-call and replay endpoints in `API/app/views/git_sync/log.py` with separate workspace and project serializers in `API/app/serializers/git_sync/log.py`
- [ ] T104 [US9] Add log types and client methods in `packages/types/src/git-sync/log.ts` and `packages/services/src/git-sync/`, and build the log list, detail view (inert text) and replay action in `WEB/components/git-sync/log/`, shown on `WS/(workspace)/git-sync/page.tsx` and `WS/projects/[projectId]/git-sync/page.tsx`
- [ ] T105 [US9] Add this story's strings to `packages/i18n/src/locales/<lang>/git-sync.json` in every locale with the `translate` skill and run `pnpm --filter=@plane/i18n check:sync`

**Checkpoint**: Failures can be diagnosed without support.

---

## Phase 10: User Story 7 - Create a branch or draft PR from a work item (Priority: P2)

**Goal**: Anyone who can edit an item can create its branch and draft PR from Plane.

**Independent Test**: From an item in a linked project, create a branch and a draft PR and confirm both on the code host and in the panel (quickstart scenario 13).

### Tests for User Story 7

- [ ] T106 [US7] Contract tests in `API/tests/contract/app/test_git_sync_actions_app.py`: who may act, link of another project, branch that does not reference the item, every action error in contracts/app-api.md, confirmation text mismatch after a title edit, titles without ASCII, no secret or title in the PR body, activity naming the member, state changes credited to the bot

### Implementation for User Story 7

- [ ] T107 [US7] Check item 2 of "Confirm early against live providers" in quickstart.md (empty commit is enough for a draft PR) and record the result under R13 in `specs/001-git-sync/research.md`, or record it as unverified if no live provider is available
- [ ] T108 [US7] Add branch creation, empty commit and draft PR methods to `API/git_sync/providers/base.py`, `github.py` and `gitlab.py`
- [ ] T109 [US7] Implement name generation, the confirmation rule for non-private repositories and both actions in `API/git_sync/actions.py`. Store the result at once so it shows in the panel, recording who acted per data-model.md `GitBranch.created_via_plane_by` and `GitPullRequest.created_via_plane_by`, and add an activity entry (R13; depends on T108)
- [ ] T110 [US7] Implement `POST I/branches/` and `POST I/pull-requests/` in `API/app/views/git_sync/development.py`, and fill `can_create` and `links` in `API/git_sync/development.py`
- [ ] T111 [US7] Add client methods in `packages/services/src/git-sync/` and the *Create branch* and *Open draft PR* actions (repository choice only when there are several, confirmation dialog, existing-branch offer) in `WEB/components/git-sync/development/`, and show the new activity entries in `WEB/components/issues/issue-detail/issue-activity/activity/`
- [ ] T112 [US7] Add this story's strings to `packages/i18n/src/locales/<lang>/git-sync.json` in every locale with the `translate` skill and run `pnpm --filter=@plane/i18n check:sync`

**Checkpoint**: Branches and draft PRs can be created in one click on a private repository with one link.

---

## Phase 11: User Story 8 - Personal connections (Priority: P3)

**Goal**: Members connect their own account, which credits their activity, and may share individual repositories.

**Independent Test**: Connect a personal account, confirm no other member can see its repositories, share one, link it as another project admin, then stop sharing (quickstart scenario 14).

### Tests for User Story 8

- [ ] T113 [US8] Contract tests in `API/tests/contract/app/test_git_sync_personal_connections_app.py`: member allowed and guest refused, flow finished twice or in another session, no member-entered URL, repositories hidden until shared, workspace admin can only remove, immediate stop on unshare, disconnect, leave, removal, deactivation and demotion to guest, and rejoining does not revive the connection

### Implementation for User Story 8

- [ ] T114 [US8] Add the `personal` and `personal_repositories` flows with the scopes in R5 to `API/git_sync/authorization.py`, `API/git_sync/providers/github.py` and `API/git_sync/providers/gitlab.py`, using only hosts configured by the instance admin
- [ ] T115 [US8] Support personal connections in `API/git_sync/connections.py`, `API/git_sync/links.py` and `API/app/views/git_sync/connection.py`: owner-only access, sharing through grants per data-model.md `GitRepositoryGrant.granted_by`, webhooks on the shared repository, and repository listings logged with `private_to`
- [ ] T116 [US8] Add `release_personal_connections` in `API/git_sync/connections.py`, call it from leave, removal and demotion in `API/app/views/workspace/member.py` and from deactivation in `API/app/views/user/base.py`, and add the 15-minute sweep to `API/bgtasks/git_sync_maintenance_task.py` and `API/celery.py`
- [ ] T117 [US8] Add the `connections` profile tab in `packages/types/src/settings.ts`, `packages/constants/src/settings/profile.ts`, `WEB/components/settings/profile/sidebar/item-categories.tsx` and `WEB/components/settings/profile/content/pages/`, with workspace choice, connect, share (with the FR-017 explanation) and disconnect in `WEB/components/git-sync/personal/`
- [ ] T118 [US8] Show other members' personal connections with their owner in the picker, only their shared repositories, and the FR-017 explanation before an owner links, in `WEB/components/git-sync/links/`
- [ ] T119 [US8] Add this story's strings to `packages/i18n/src/locales/<lang>/git-sync.json` in every locale with the `translate` skill and run `pnpm --filter=@plane/i18n check:sync`

**Checkpoint**: Personal accounts work without exposing repositories, and revocation is immediate.

---

## Phase 12: User Story 10 - Move off the legacy GitHub integration (Priority: P3)

**Goal**: All legacy workspaces are carried over completely, with no surprise activity in their repositories.

**Independent Test**: Migrate a workspace with legacy data twice and concurrently, compare before and after, and confirm that legacy credentials are gone (quickstart scenario 18).

### Tests for User Story 10

- [ ] T120 [US10] Test migration in `API/tests/unit/git_sync/test_git_sync_legacy_migration.py` and its endpoint in `API/tests/contract/app/test_git_sync_legacy_migration_app.py`: equal counts, repeated and concurrent runs, failure before verification leaves legacy data intact, automation and comments off, connection needs re-authorizing, legacy secrets scrubbed, API tokens overwritten and deactivated without cascading, Slack rows unchanged

### Implementation for User Story 10

- [ ] T121 [US10] Implement `API/git_sync/legacy_migration.py` per R14: advisory lock, copy by legacy id, compare counts, then scrub. Track progress per data-model.md `GitLegacyMigration.counts`, `GitLegacyMigration.verified_at` and `GitLegacyMigration.scrubbed_at`
- [ ] T122 [US10] Add `POST …/legacy-migration/` in `API/app/views/git_sync/legacy_migration.py`, the migration status in `API/app/views/git_sync/settings.py`, the command `API/db/management/commands/migrate_legacy_git_integration.py`, and a daily sweep in `API/bgtasks/git_sync_maintenance_task.py` and `API/celery.py`. Migration must run even where the feature is switched off, making no provider calls
- [ ] T123 [US10] Let an admin confirm a migrated github.com connection through the installation flow in `API/git_sync/authorization.py`, attaching to the existing connection so its links start working; test it in `API/tests/contract/app/test_git_sync_installation_app.py`
- [ ] T124 [US10] Start migration when an admin first opens `WS/(workspace)/git-sync/page.tsx` and show its status. Route `WS/(workspace)/integrations/page.tsx` again in `WEB/app/routes/core.ts` as a read-only view with a banner, without calling the deleted legacy endpoints
- [ ] T125 [US10] Add this story's strings to `packages/i18n/src/locales/<lang>/git-sync.json` in every locale with the `translate` skill and run `pnpm --filter=@plane/i18n check:sync`

**Checkpoint**: The legacy integration can be retired in 1.17.

---

## Phase 13: Polish & Cross-Cutting Concerns

**Purpose**: Public API, telemetry, remaining retention, and checks across all stories

- [ ] T126 [P] Contract tests for the public API in `API/tests/contract/api/test_git_sync_public_api.py`: parity with the app for permissions, validation and errors, 404 for hidden items and when the feature is off, pagination, throttling
- [ ] T127 Implement the three endpoints of contracts/public-api.md in `API/api/views/git_sync.py`, `API/api/serializers/git_sync.py` and `API/api/urls/git_sync.py` with OpenAPI decorators, calling `API/git_sync/development.py` and `API/git_sync/links.py` (depends on T126)
- [ ] T128 [P] Test across workspaces in `API/tests/contract/app/test_git_sync_isolation_app.py`: every endpoint with another workspace's ids, forged deliveries, and the same repository linked by two workspaces (SC-007)
- [ ] T129 [P] Test for leaks in `API/tests/contract/app/test_git_sync_secret_leaks_app.py`: run a full flow with marker secrets, then search database rows, API responses, captured logs, exports and Redis (SC-006); also confirm that `API/space/` responses contain no Git Sync data (FR-030)
- [ ] T130 [P] Add the deletion of unreferenced commits 90 days after a repository's last link was removed to `API/bgtasks/git_sync_maintenance_task.py`, with a test in `API/tests/unit/bg_tasks/test_git_sync_maintenance_task.py` (FR-060)
- [ ] T131 [P] Add the counts listed in R15 to `API/license/bgtasks/telemetry_metrics.py`, with a test in `API/tests/unit/bg_tasks/test_git_sync_telemetry.py` that no payload, title or credential is included (FR-061)
- [ ] T132 [P] Write operator notes in `docs/git-sync.md`: App and OAuth registration and permissions, private-host approval, `SECRET_KEY` changes, the 5 MB delivery limit, worker capacity and latency, and the legacy migration command
- [ ] T133 [P] Run the `react-doctor` skill on the changed React code in `apps/web` and `apps/admin` and fix what it reports
- [ ] T134 Run every command under "Automated checks" in `specs/001-git-sync/quickstart.md` and fix failures
- [ ] T135 Run all 19 scenarios in `specs/001-git-sync/quickstart.md` and record any that could not be run for lack of a live provider

---

## Dependencies & Execution Order

### Phase dependencies

- **Setup** → **Foundational** → everything else.
- **Polish** follows the stories being released. T127 needs US2 and US3; T130 needs US3.

### Story dependencies

```text
Foundational ─► US1 ─► US2 ─► US3 ─┬─► US4 ─► US5
                        │          ├─► US6
                        │          ├─► US9
                        │          └─► US7
                        ├─► US8
                        └─► US10
```

The first stories build on each other: a link needs a connection, and activity needs a link. Factories and the fake provider still let each story's backend be tested alone.

| Story | Needs | Note |
|---|---|---|
| US1 | Foundational | |
| US2 | US1 | |
| US3 | US2 | Includes contributor reference scoping |
| US4 | US3 | Includes the contributor default |
| US5 | US4 | |
| US6, US9, US7 | US3 | Independent of each other; some US7 and US9 tests about state changes need US4 |
| US8 | US2 | Crediting through a personal connection is visible once US4 exists |
| US10 | US2 | Switching automation and comments on afterwards needs US4 and US6 |

### Within each story

Tests → provider methods → domain logic → endpoints and tasks → services, types and stores → screens → translations.

### Files shared by several stories

Merge changes to these one at a time when stories run in parallel: `API/git_sync/providers/*.py`, `API/git_sync/links.py`, `API/git_sync/ingest.py`, `API/app/urls/git_sync.py`, `API/app/serializers/git_sync/link.py`, `API/celery.py`, `API/settings/common.py`, `WEB/components/git-sync/links/`, and the `git-sync.json` locale files.

---

## Parallel Examples

```text
Foundational  T004, T005, T006, T007, T008, T009, T010, T011   (one model file each)
              T015, T016, T017        then  T019, T020
US1           T031, T032, T033, T034      then  T037, T038
US2           T050, T051
US3           T059, T060, T061, T062       T065 alongside T063 or T064
US4           T074, T075, T076
US5           no [P] tasks; can run alongside US6, US9 or US7
US6           T091, T092
US9, US7      no [P] tasks; each story can run alongside the other
US8, US10     no [P] tasks; can run alongside each other and any P2 story
Polish        T126, T128, T129, T130, T131, T132, T133
```

---

## Implementation Strategy

### MVP

US1 is the smallest part that can be shown and tested, and it settles the riskiest question: reaching private hosts safely. By itself it gives users nothing on their work items. **The first release worth giving to users is US1–US4** (all P1 stories), as in plan.md.

1. Complete Setup and Foundational.
2. Complete US1, then stop and check quickstart scenarios 1–5.
3. Complete US2, US3 and US4, checking each at its checkpoint.
4. Run the leak and isolation tests (T129, T128) before any customer uses it, then start the Cloud beta behind the workspace switch.

### Incremental delivery

- **Beta additions**: US5, US6, US9 and US7, in any order. Release US6 only after its live checks (T093) are done.
- **Before general availability**: US8, US10 and Polish.

---

## Decisions made while generating tasks

Nobody was available to confirm these.

1. **Tests are included**, because the repository requires them.
2. **30-day log deletion moved to Foundational** (plan.md has it in step 11), because call logs are stored from US1 onwards.
3. **Translations are done in each story** (plan.md has them in step 11), because CI fails when locales have different keys.
4. **One migration for all tables**, to avoid repeated lockfile conflicts.
5. **Five domain modules not named in plan.md** were added to `API/git_sync/`: `connections.py`, `links.py`, `intake.py`, `development.py` and `log.py`. They let the app API, public API and tasks share one implementation.
6. **The public API is in Polish**, since it spans US2 and US3 and belongs to no single story.

The "Points for the Spec's Author" in plan.md are still open. Point 1 (migrated github.com connections need an admin's confirmation) affects T121 and T123, so settle it before US10 starts.
