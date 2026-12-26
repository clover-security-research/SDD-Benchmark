---

description: "Task list for Gitea Apps"
---

# Tasks: Gitea Apps

**Input**: Design documents from `/specs/001-gitea-apps/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included, because the plan's Testing section and SC-003 to SC-007 and SC-011 require them. They are kept to the fewest that cover the behavior, as `AGENTS.md` asks.

**Organization**: Grouped by user story, in priority order.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel with neighboring [P] tasks: different files, no dependency on unfinished tasks
- **[Story]**: the user story in spec.md
- `R-n` is a section of [research.md](research.md); `FR-nnn` and `SC-nnn` are in [spec.md](spec.md)
- "data-model.md → `table.field`" cites the canonical definition of each listed field, including its constraints. Follow it there; it is not repeated here.

## Conventions for every task

- Read the `docs/` guides that `AGENTS.md` names for the area before editing.
- New strings go only to `options/locale/locale_en-US.json`, in the task that needs them. This append-only file is ignored when marking tasks [P].
- After each story: `make fmt`, the matching `make lint-*`, and `make generate-swagger` if the API changed. Commit the generated files.
- Record audit events in the task that adds the behavior. Never put secrets in logs, audit metadata, flash messages, URLs or sessions.
- Name integration tests `TestApp...` so that `make test-integration#TestApp` selects them.

## Decisions made while generating tasks

- **MVP is stories 1 to 4**, as the spec states, not story 1 alone. `[app] ENABLED` stays `false` by default until T070.
- **OAuth2 sign-in for app rows is refused from the foundation on** (T026). App rows exist from story 1, but the limits on user tokens arrive in story 5. Without this, an app could obtain an ordinary, unrestricted OAuth2 token in between.
- **Reductions are applied to installations from story 2 on** (T042), although story 7 owns consent. Otherwise removing and re-adding a permission before story 7 would restore it without approval.
- **Bot reviews never count as official from the foundation on** (T014), because bots can review as soon as story 3 works.
- **Checks spanning stories are in the later story**: suspension of user tokens in story 5, and queued events in story 6.
- **App requests notify owners in-app only.** The spec requires email only for permission changes.

---

## Phase 1: Setup

**Purpose**: Confirm the starting point and add configuration

- [X] T001 Confirm the next free migration numbers in `modelmigration/migrations.go` (369 is the last one at planning time) and use them wherever these tasks say 370 and 371
- [X] T002 If the PRD has become available, reconcile every **PRD-check** item in `specs/001-gitea-apps/contracts/`, `specs/001-gitea-apps/data-model.md` and `specs/001-gitea-apps/research.md`; otherwise leave the markers and report this as open in the story 1 pull request
- [X] T003 [P] Add the `[app]` section with the keys, defaults and clamping of R-20 in `modules/setting/app.go`, load it from `modules/setting/setting.go`, and test clamping in `modules/setting/app_test.go`. Use `ENABLED = false` as default for now (T070 changes it)
- [X] T004 [P] Document the `[app]` keys in `custom/conf/app.example.ini`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, bot identity, credential kinds, the permission resolver, and refusal by default on every surface

**⚠️ CRITICAL**: No user story can start before this phase is complete

### Tables and models

- [X] T005 Define `PermissionSet` (get, set, `min`, exceeds, difference) and `EventSet` with fixed bit numbers and the event-to-permission map of [webhooks.md](contracts/webhooks.md) in `models/app/permission.go`, with a table test in `models/app/permission_test.go`. Constraints: data-model.md → `PermissionSet.perm_contents`, `PermissionSet.perm_issues`, `PermissionSet.perm_pull_requests`, `PermissionSet.perm_statuses`, `PermissionSet.perm_releases`, `PermissionSet.perm_packages`, `PermissionSet.perm_members`, `EventSet`
- [X] T006 [P] Create the `app` model and its queries in `models/app/app.go`. Constraints: data-model.md → `app.owner_id`, `app.bot_user_id`, `app.oauth2_application_id`, `app.webhook_id`, `app.slug`, `app.name`, `app.homepage_url`, `app.webhook_secret_encrypted`, `app.consent_revision`, `app.epoch`
- [X] T007 [P] Create the `app_key` model in `models/app/key.go`. Constraints: data-model.md → `app_key.id`, `app_key.app_id`, `app_key.public_key`, `app_key.fingerprint`
- [X] T008 [P] Create the `app_installation` and `app_installation_repo` models in `models/app/installation.go`. Constraints: data-model.md → `app_installation.app_id`, `app_installation.account_id`, `app_installation.all_repositories`, `app_installation.reviewed_revision`, `app_installation.reviewed_snapshot`, `app_installation.epoch`, `app_installation_repo.installation_id`, `app_installation_repo.repo_id`
- [X] T009 [P] Create the `app_installation_token` and `app_installation_token_repo` models in `models/app/installation_token.go`. Constraints: data-model.md → `app_installation_token.token_hash`, `app_installation_token.installation_id`, `app_installation_token.key_id`, `app_installation_token.all_repositories`, `app_installation_token.is_narrowed`, `app_installation_token.app_epoch`, `app_installation_token.installation_epoch`, `app_installation_token.expires_unix`, `app_installation_token_repo.token_id`, `app_installation_token_repo.repo_id`
- [X] T010 [P] Create the `app_refresh_token`, `app_manifest`, `app_request` and `app_commit_attribution` models in `models/app/refresh_token.go`, `models/app/manifest.go`, `models/app/request.go` and `models/app/commit_attribution.go`. Constraints: data-model.md → `app_refresh_token.grant_id`, `app_refresh_token.expires_unix`, `app_manifest.draft_hash`, `app_manifest.logo`, `app_manifest.code_hash`, `app_manifest.private_key_encrypted`, `app_manifest.expires_unix`, `app_request.app_id`, `app_request.account_id`, `app_request.repo_id`, `app_commit_attribution.repo_id`, `app_commit_attribution.commit_sha`
- [X] T011 [P] Add the new columns to the structs in `models/auth/oauth2.go`, `models/webhook/webhook.go`, `models/webhook/hooktask.go`, `models/issues/issue.go`, `models/issues/comment.go`, `models/issues/review.go`, `models/repo/release.go` and `models/activities/notification.go`. Constraints: data-model.md → `oauth2_application.app_id`, `webhook.app_id`, `hook_task.app_installation_id`, `hook_task.app_repo_id`, `hook_task.app_epoch`, `hook_task.installation_epoch`, `hook_task.is_app_lifecycle`, `issue.via_app_bot_id`, `comment.via_app_bot_id`, `review.via_app_bot_id`, `release.via_app_bot_id`, `notification.app_id`, `notification.app_account_id`
- [X] T012 Write migrations 370 (new tables) and 371 (new columns) in `modelmigration/v29/v370.go` and `modelmigration/v29/v371.go` with `SyncWithOptions`, register them in `modelmigration/migrations.go`, and test both in `modelmigration/v29/v371_test.go`: existing rows get 0 in the new columns (depends on T005–T011)

### Bot identity

- [X] T013 Add `UserTypeAppBot` and `IsAppBot()`, make `IsTypeBot()` true for it, and add creation of `<slug>[bot]` with the email format of R-13 in `models/user/user.go`. Leave app bots out of `AdminListedUserTypes`, user counts and seats, and render them as bots in `services/convert/user.go` and `templates/shared/user/user_type_label.tmpl`. Constraint: data-model.md → `user.type` (described there as the new type value for the `user` table)
- [X] T014 Refuse app bots wherever FR-003 and FR-004 forbid them (R-13), with one table test in `services/user/user_test.go`:
  - sign-in, password and admin flag in `services/auth/signin.go`, `services/user/update.go`, `cmd/admin_user_change_type.go`
  - tokens and keys in `models/auth/access_token.go`, `routers/api/v1/user/app.go`, `cmd/admin_user_generate_access_token.go`, `routers/api/v1/admin/user.go`
  - `sudo` and impersonation in `routers/api/v1/api.go`, `services/auth/impersonate.go`
  - editing and deleting in `routers/web/admin/users.go`, `services/user/user.go`, `cmd/admin_user_delete.go`
  - team, collaborator and repository ownership in `services/org/team.go`, `services/repository/collaboration.go`, `services/repository/transfer.go`
  - official reviews: `IsOfficialReviewer` in `models/issues/review.go` and `IsUserOfficialReviewer` in `models/git/protected_branch.go` return false (FR-054)

### Credentials and permissions

- [X] T015 Add the `app-installation` and `app-user` credential kinds of R-2 in `models/user/user_extdata.go`: encoding, `GetDoerTokenScope` returning `(AccessTokenScopeNone, true)`, `DoerIsSiteAdminFullAccess` false, `GetDoerCredential`. Make `GetDoerPermissionUser` in `models/user/user_system.go` dispatch by prefix and clear `IsAdmin` for app users. Test round trips in `models/user/user_system_test.go`
- [X] T016 Implement credential lookup and coverage in `models/app/credential.go`: one joined query for each kind that applies "When does a credential work?" in data-model.md, and the coverage rules of R-10. Test expiry, epochs, deleted key, "all", "selected", "narrowed", later-added and removed repositories in `models/app/credential_test.go` (depends on T005–T010, T015)
- [X] T017 Implement the app permission resolver in `models/perm/access/app_permission.go` (R-4): app grant on `Permission`, unit modes from the grant or `min(user, grant)`, the user's side computed without app data and `IsAdmin`, metadata counting as access in `HasAnyUnitAccess*`, no public or "everyone" access added (depends on T016)
- [X] T018 Use the resolver from `GetDoerRepoPermission` and `GetIndividualUserRepoPermission` in `models/perm/access/repo_permission.go`; return no access for app bots without app data; make `IsUserRepoAdmin` and `IsUserRealRepoAdmin` false for app doers; add `Permission.CanAccessCommitStatus` as in R-5 (depends on T017)
- [X] T019 Table-test the resolver over user role × grant × coverage, including a site administrator and a public uncovered repository, in `models/perm/access/app_permission_test.go` (SC-005)
- [X] T020 [P] Restrict lists to covered repositories in `DoerTokenRepoCond`, `DoerTokenAllowsRepo`, `AccessibleRepositoryCondition` and `SearchRepositoryCondition` in `models/repo/repo_list.go`, using table names in subqueries because `models/repo` cannot import `models/app` (R-6). Test in `models/repo/repo_list_test.go`
- [X] T021 [P] Set `allPublic` to false and apply coverage for app doers in `SearchIssuesRepoIDs` in `routers/common/issue_filter.go`, and limit owner visibility for installation tokens in `HasOrgOrUserVisible` in `models/organization/org.go` and `IsUserVisibleToViewer` in `models/user/user.go` (R-6)

### Refusal by default

- [X] T022 Add the `appAccess(category, level)` pre-middleware annotation and the check after authentication in `routers/api/v1/api.go`: app doers get 403 on every route without it; adapted scope checks skip app doers only when it is present; issue routes check the category of the loaded item (R-3, R-4)
- [X] T023 Add `webAuth.AllowApp` in `routers/web/web.go` and return 403 to app doers on all other web routes, including feeds and `/login/oauth/userinfo` (R-3)
- [X] T024 Refuse app doers in `determineAccessMode` in `services/context/package.go` and in `reqPackageAccess` in `routers/api/packages/api.go` until T055 adds their access
- [X] T025 [P] Exclude `app_id != 0` from every system, default, owner and repository webhook query and deletion in `models/webhook/webhook_system.go` and `models/webhook/webhook.go`, and refuse such rows in the generic replay in `services/webhook/webhook.go`. Test in `models/webhook/webhook_system_test.go` (R-15)
- [X] T026 [P] Exclude `app_id != 0` from every ordinary list, edit and delete query in `models/auth/oauth2.go` and `models/auth/oauth2_list.go`, and refuse such rows in authorize, grant, token and introspect in `routers/web/auth/oauth2_provider.go` until T073. Test in `models/auth/oauth2_test.go` (R-12)

### Work done after the request

- [X] T027 Add `PusherExtDoerData` to `PushUpdateOptions` in `modules/repository/push.go`, fill it in `routers/private/hook_post_receive.go` and the API callers of push updates, and restore the doer in `services/repository/push.go`. If the credential has ended, skip commit references but process the push (R-9)
- [X] T028 Review every other place that stores only a user id and acts later (`services/automerge/`, `services/pull/`, `services/task/`, `services/repository/`, `services/actions/`), fix those reachable with an app credential, and add the findings to R-9 in `specs/001-gitea-apps/research.md`
- [X] T029 [P] Define the audit actions of data-model.md in `models/audit/action.go`, and record the credential's app name and id with the actor in `services/audit/actor.go` (FR-059, FR-060)

**Checkpoint**: Existing tests pass unchanged (SC-011). App credentials exist as a concept and are refused everywhere.

---

## Phase 3: User Story 1 - Register an app and manage its keys (Priority: P1)

**Goal**: A user or organization owner registers, edits and deletes an app with its bot account, and the app authenticates with its own key.

**Independent Test**: Register an app, generate a key, and call `GET /api/v1/app` with a request signed by that key.

### Tests for User Story 1

- [X] T030 [P] [US1] Table-test JWT validation in `services/auth/app_jwt_test.go`: wrong issuer for the key, unknown or missing `kid`, algorithm other than RS256, missing `iat` or `exp`, lifetime over 600 seconds, clock leeway, numeric and string `iss`, suspended app
- [X] T031 [P] [US1] Integration test in `tests/integration/app_register_test.go`: register for a user and an organization, refusal for a member who is not an owner, third key refused, deleted key refused, JWT refused on `/user`, bot cannot sign in, an account owning an app cannot be deleted or purged

### Implementation for User Story 1

- [X] T032 [US1] Implement create, update and delete in `services/app/app.go`: app, bot account, OAuth2 row and webhook row in one transaction under a per-owner lock; `MAX_APPS_PER_OWNER`; `ALLOW_USER_APPS`; URL, callback and event-permission validation; deletion as in "Cleanup" of data-model.md, covering all app tables. Constraints: data-model.md → `app.slug`, `app.name`, `app.homepage_url`, and the rules below the `app` table
- [X] T033 [P] [US1] Implement key generation and deletion under the per-app lock in `services/app/key.go`; deleting a key also deletes its installation tokens (R-11, FR-005, FR-006). Constraints: data-model.md → `app_key.app_id`, `app_key.fingerprint`
- [X] T034 [P] [US1] Implement replacing the client secret and the webhook secret in `services/app/secret.go` (FR-007). Constraint: data-model.md → `app.webhook_secret_encrypted`
- [X] T035 [P] [US1] Add a helper to `modules/avatar/avatar.go` that always decodes, crops and re-encodes to a 256x256 PNG, with a test in `modules/avatar/avatar_test.go`; use it for logo upload, stored as the bot's avatar, in `services/app/logo.go` (R-17, FR-048)
- [X] T036 [US1] Implement the app JWT method in `services/auth/app_jwt.go` in the order given in R-11, and select it by route annotation in `routers/api/v1/api.go` so that it is never tried elsewhere
- [X] T037 [US1] Add the `App` object in `modules/structs/app.go`, its conversion in `services/convert/app.go`, `GET /app` in `routers/api/v1/app/app.go`, its route in `routers/api/v1/api.go` and its Swagger response in `routers/api/v1/swagger/app.go`
- [X] T038 [US1] Add the app list, form, keys, secrets and delete pages for users and organizations: forms in `services/forms/app_form.go`, shared handlers in `routers/web/shared/app/app.go`, routes in `routers/web/web.go`, templates in `templates/app/settings/`, and navigation in `templates/user/settings/navbar.tmpl` and `templates/org/settings/navbar.tmpl`. Show new private keys and client secrets only in the response that created them
- [X] T039 [P] [US1] Add the slug preview in `web_src/js/features/app.ts` and register it in `web_src/js/index.ts`
- [X] T040 [US1] Refuse deleting or purging an account that owns apps in `services/user/user.go` and `services/org/org.go`, with a clear message in the web, API and CLI paths

**Checkpoint**: Story 1 works alone: an app can prove its identity and nothing more.

---

## Phase 4: User Story 2 - Install an app on chosen repositories (Priority: P1)

**Goal**: An account owner reviews an app and installs it for all or selected repositories.

**Independent Test**: Install an app on two of five repositories and confirm that the installation shows exactly the reviewed permissions, events and repositories.

### Tests for User Story 2

- [X] T041 [P] [US2] Integration test in `tests/integration/app_install_test.go`: selection, redirect with `installation_id`, no callback URL, second install leads to the existing one, stale `consent_revision`, private app gives 404 to outsiders, refusal for non-owners and for site administrators who are not owners, "all" follows created and transferred repositories, an empty selection covers nothing, removing then re-adding a permission does not restore it

### Implementation for User Story 2

- [X] T042 [US2] Extend app update in `services/app/app.go`: when permissions or events change, raise `consent_revision` and lower all installations in the same transaction and under the per-app lock; additions stay inactive (R-14, FR-016). Constraints: data-model.md → `app.consent_revision`, `app_installation.reviewed_revision`
- [X] T043 [US2] Implement who may manage an account's installations and who may see an app (FR-012, FR-013, FR-019) in `services/app/access.go`, used by both web and API; site administrators get no owner rights
- [X] T044 [US2] Implement install, change of selection, and adding or removing repositories in `services/app/installation.go` under the per-app lock, with audit events. Constraints: data-model.md → `app_installation.app_id`, `app_installation.account_id`, `app_installation.all_repositories`, `app_installation.reviewed_snapshot`, `app_installation_repo.repo_id` (depends on T042, T043)
- [X] T045 [US2] Add the directory, app page and install page in `routers/web/app/app.go` and `routers/web/app/install.go`, routes in `routers/web/web.go`, templates in `templates/app/`. Use the plain-language texts of [web-ui.md](contracts/web-ui.md), and redirect only to the first registered callback URL (FR-014, FR-018)
- [X] T046 [US2] Add the installation list and detail pages with selection for users and organizations in `routers/web/shared/app/installation.go`, `templates/app/installation/`, `routers/web/web.go` and the two settings navbars; flag apps whose owner is deactivated
- [X] T047 [P] [US2] Add the repository picker in `web_src/js/features/app.ts`
- [X] T048 [US2] Add the REST endpoints for list, get, install, `PATCH` and repositories under `{base}` in `routers/api/v1/app/manage.go`, and `GET /apps/{slug}` in `routers/api/v1/app/app.go`, with `AppInstallation` in `modules/structs/app.go` and `services/convert/app.go`, routes and Swagger responses ([rest-api.md](contracts/rest-api.md), "Managing installations")
- [X] T049 [US2] Add the app JWT endpoints `GET /app/installations`, `GET /app/installations/{id}` and the three `.../installation` lookups in `routers/api/v1/app/installation.go`, with the same 404 for another app's installation (FR-011)

**Checkpoint**: Stories 1 and 2 work. Consent is recorded; no token exists yet.

---

## Phase 5: User Story 3 - Work with short-lived installation tokens (Priority: P1)

**Goal**: An app uses a one-hour token for REST, Git over HTTP, LFS and packages as its bot account, limited to what was approved.

**Independent Test**: Issue a token for a selected-repositories installation and exercise every surface against a covered and an uncovered repository.

### Tests for User Story 3

- [X] T050 [P] [US3] Integration test of issue and revoke in `tests/integration/app_token_test.go`: defaults, narrowing, each 422 case of [rest-api.md](contracts/rest-api.md), 403 when suspended, 404 for another app, expiry, revocation, 401 instead of anonymous access for a refused token
- [X] T051 [P] [US3] Route sweep over `templates/swagger/v1-swagger.generated.json` in `tests/integration/app_sweep_test.go`: a metadata-only token has no success outside the metadata list, and a token with all permissions gets 403 on every operation missing from "What app tokens may do" (SC-004)
- [X] T052 [P] [US3] Surface test in `tests/integration/app_surface_test.go`: covered private, uncovered private and uncovered public repository on REST, lists and search, Git, LFS, release and attachment downloads, and each package registry type, including unlinked packages and publishing

### Implementation for User Story 3

- [X] T053 [US3] Implement issue, narrow and revoke in `services/app/token.go` (R-10, FR-023, FR-024, FR-028): grant `min(approved, requested)`, both epochs recorded, audit event. Constraints: data-model.md → `app_installation_token.token_hash`, `app_installation_token.is_narrowed`, `app_installation_token.expires_unix`, `app_installation_token_repo.token_id`, `app_installation_token_repo.repo_id`
- [X] T054 [US3] Resolve `gti_` tokens in one function in `services/auth/app_token.go`, called from `Basic.VerifyAuthToken` in `services/auth/basic.go` and `OAuth2.userFromToken` in `services/auth/oauth2.go` before the password fallback; an unresolved token gives 401 (R-8)
- [X] T055 [US3] Give app doers package access through `services/context/package.go` and `models/packages/` (R-7, FR-026):
  - app branch in `determineAccessMode` in `services/context/package.go`
  - context filter in `models/packages/filter.go`, set by middleware in `routers/api/packages/api.go` and the package group of `routers/api/v1/api.go`
  - filter applied in all functions listed in R-7 in `models/packages/package.go`, `package_version.go`, `package_file.go`, `package_property.go` and `package_blob.go`, and in searches of the subdirectories such as `models/packages/cran/search.go`
  - `TryInsertPackage` and linking in `services/packages/package_update.go`
- [X] T056 [US3] Embed `ExtDoerData` in registry tokens, expire them no later than the original credential, and resolve them on each request in `services/packages/auth.go` and `routers/api/packages/auth.go` (R-7; depends on T054)
- [X] T057 [US3] Add `POST /app/installations/{id}/access_tokens`, `GET /installation/repositories` and `DELETE /installation/token` in `routers/api/v1/app/token.go`, with objects, routes and Swagger responses
- [X] T058 [US3] Annotate the metadata, contents and public instance information routes of "What app tokens may do" in `routers/api/v1/api.go`, and restrict code search in `routers/api/v1/repo/code_search.go`
- [X] T059 [US3] Annotate the issue and pull request routes in `routers/api/v1/api.go`. In `routers/api/v1/repo/issue.go` require `type` for app doers; in `routers/api/v1/repo/pull.go` apply the pull request rules of R-5, including contents read for diffs and coverage of the other repository
- [X] T060 [US3] Annotate the commit status, release, package and member routes in `routers/api/v1/api.go`; use `CanAccessCommitStatus` in `routers/api/v1/repo/status.go`; require contents write to move or delete tags in `routers/api/v1/repo/release.go` and `routers/api/v1/repo/release_tags.go`; limit members to the installation's account in `routers/api/v1/org/member.go` (R-5, FR-055)
- [X] T061 [US3] Require contents and pull request write before any allowlist in `isUserAllowedToMergeInRepoBranch` in `services/pull/merge.go`, and answer 422 to `merge_when_checks_succeed` from app doers in `routers/api/v1/repo/pull.go` (R-5, FR-027)
- [X] T062 [US3] Admit app doers to Git over HTTP, LFS and downloads: `AllowApp` on those routes in `routers/web/web.go`; no anonymous pull and no push-to-create in `routers/web/repo/githttp.go`; the credential in LFS tokens in `services/lfs/server.go`; contents write before allowlists and pull request write for `refs/for` in `routers/private/hook_pre_receive.go`; category check on attachments in `routers/web/repo/attachment.go` (R-5, R-8, FR-053)
- [X] T063 [US3] Add the every-minute cleanup of expired installation tokens in `services/cron/tasks_basic.go` and `services/app/cleanup.go`

**Checkpoint**: An app can work, and the sweep and surface tests prove that it cannot exceed its approval.

---

## Phase 6: User Story 4 - Stop an app immediately (Priority: P1) 🎯 MVP complete

**Goal**: Owners suspend or uninstall an app, and site administrators suspend it instance-wide, effective from the next request.

**Independent Test**: Hold valid credentials, suspend the installation, and confirm that the next request with each is refused. The user token part is in T072, once such tokens exist.

### Tests for User Story 4

- [X] T064 [P] [US4] Integration test in `tests/integration/app_suspend_test.go`: suspend, uninstall, key deletion, revocation, selection, transfer, instance-wide suspension and feature switch, each checked on the next request with an installation, a registry and an LFS token; an old token stays dead after unsuspension; a token issued during a suspension never works; owners cannot lift an instance-wide suspension

### Implementation for User Story 4

- [X] T065 [US4] Implement suspend, unsuspend and uninstall of installations, and instance-wide suspend and unsuspend, in `services/app/suspend.go` with audit events (FR-029, FR-030, FR-032). Constraints: data-model.md → `app_installation.epoch`, `app.epoch`
- [X] T066 [US4] Add **Suspend** with one confirmation, **Unsuspend** and **Uninstall** to `routers/web/shared/app/installation.go` and `templates/app/installation/`, and the matching `suspended` and `DELETE` endpoints to `routers/api/v1/app/manage.go` (SC-003)
- [X] T067 [US4] Add a minimal **Apps** page with suspend and unsuspend in `routers/web/admin/apps.go`, `templates/admin/app/list.tmpl` and `templates/admin/navbar.tmpl`, and `PUT` and `DELETE /admin/apps/{slug}/suspended` in `routers/api/v1/admin/app.go`
- [X] T068 [P] [US4] Remove selection, token and request rows when a repository is transferred in `services/repository/transfer.go` or deleted in `services/repository/delete.go`, where commit attribution is removed too (FR-031)
- [X] T069 [P] [US4] Uninstall an account's installations when it is deleted, in `services/user/delete.go` and `services/org/org.go`
- [X] T070 [US4] After T064 passes, change the default of `[app] ENABLED` to `true` in `modules/setting/app.go` and `custom/conf/app.example.ini`
- [X] T071 [US4] e2e test in `tests/e2e/app.test.ts`: register, install on a selected repository, suspend

**Checkpoint**: Minimum viable product. Everything after this can ship separately.

---

## Phase 7: User Story 5 - Act on behalf of a signed-in user (Priority: P2)

**Goal**: A user authorizes an app, which then acts within both the user's and the installation's limits and is credited with a badge.

**Independent Test**: Authorize an app as a user with mixed read and write access and compare what the token can do with what the user and the installation each allow.

### Tests for User Story 5

- [X] T072 [P] [US5] Integration test in `tests/integration/app_user_token_test.go`: the role and coverage cases of the story's scenarios; a site administrator gains nothing; revocation, deactivation, lost access, suspension of one installation while another keeps working, and instance-wide suspension on the next request; refresh token reuse, also concurrent, ends the authorization; a reader can comment with *issues: write* but cannot edit their own issue with *issues: read*; a commit reference cannot close an issue in an uncovered repository

### Implementation for User Story 5

- [X] T073 [US5] Replace the refusal of T026 with the app rules of R-12 in `routers/web/auth/oauth2_provider.go` and `services/oauth2_provider/access_token.go`: exact callback match, always ask for consent, ignored access scopes, clamped lifetimes, refusal when suspended or switched off (FR-033, FR-036)
- [X] T074 [US5] Track refresh tokens individually with a conditional update, delete the grant on reuse, and clean up on revocation in `services/oauth2_provider/access_token.go`, `models/app/refresh_token.go` and `models/auth/oauth2.go`; add expired ones to `services/app/cleanup.go`. Constraints: data-model.md → `app_refresh_token.grant_id`, `app_refresh_token.expires_unix`
- [X] T075 [US5] Resolve user tokens of apps to the `app-user` credential, with 401 when the app is suspended, in `services/auth/app_token.go` and `services/auth/oauth2.go`; the restrictions of T053–T062 then apply to them (FR-034, FR-035)
- [X] T076 [P] [US5] Name the app and its owner on `templates/user/auth/grant.tmpl`, and list and revoke authorized apps with audit events in `routers/web/user/setting/oauth2_common.go` and `templates/user/settings/grants_oauth2.tmpl` (FR-037)
- [X] T077 [US5] Add `GET /user/installations` and `GET /user/installations/{id}/repositories` in `routers/api/v1/app/user.go`, and annotate `GET /user` to return public profile fields only in `routers/api/v1/user/user.go`
- [X] T078 [US5] Record `via_app_bot_id` from the doer at creation in `services/issue/issue.go`, `services/issue/comments.go`, `services/pull/pull.go`, `services/pull/review.go` and `services/release/release.go`, and commits made through the API in `services/repository/files/` (R-18, FR-038). Constraints: data-model.md → `app_commit_attribution.repo_id`, `app_commit_attribution.commit_sha`
- [X] T079 [US5] Show the "via <app>" badge with a shared template `templates/shared/user/via_app.tmpl` on issues, comments, reviews, releases and commits, and expose `performed_via_app` in `modules/structs/` and `services/convert/` for the objects listed in [rest-api.md](contracts/rest-api.md) (depends on T078)

**Checkpoint**: User tokens work and never exceed the user (SC-005).

---

## Phase 8: User Story 6 - Receive events from all installations (Priority: P2)

**Goal**: One signed event stream per app, limited to covered repositories and approved data.

**Independent Test**: Install on selected repositories, trigger events in covered and uncovered repositories, and inspect what arrives.

### Tests for User Story 6

- [X] T080 [P] [US6] Integration test in `tests/integration/app_webhook_test.go`: signature and `installation` object; nothing for an uncovered repository or unapproved event; queued events dropped after suspend and unsuspend and not listed; lifecycle events including `suspended` and `deleted`; none when suspended instance-wide; redelivery refused after coverage ends; deletion event of a covered repository; `issue_comment` split by category; `member` added and removed; denied destination

### Implementation for User Story 6

- [X] T081 [P] [US6] Add the `member`, `installation` and `installation_repositories` event types in `modules/webhook/type.go` and their payloads, with the `installation` object, in `modules/structs/hook.go`; keep them out of the ordinary webhook forms
- [X] T082 [US6] Add the organization member notifier method in `services/notify/notifier.go`, `services/notify/notify.go` and `services/notify/null.go`, and call it from `services/org/user.go` and `services/org/team.go` only when a user joins or leaves the organization
- [X] T083 [US6] Implement fan-out in `services/webhook/app_event.go`: one task per matching installation, called from `PrepareWebhooks` in `services/webhook/webhook.go`, and member events from `services/webhook/notifier.go` (R-15, FR-040). Constraints: data-model.md → `hook_task.app_installation_id`, `hook_task.app_repo_id`, `hook_task.app_epoch`, `hook_task.installation_epoch`
- [X] T084 [US6] Check app tasks again before sending, delete those whose access ended, and fill in the decrypted secret just before signing in `services/webhook/deliver.go`; the secret must not reach the delivery history (FR-007, FR-040)
- [X] T085 [US6] Send lifecycle events from `services/app/installation.go`, `services/app/suspend.go`, `services/repository/transfer.go` and `services/repository/delete.go`, using a payload captured before rows are deleted (FR-042). Constraint: data-model.md → `hook_task.is_app_lifecycle`
- [X] T086 [US6] Add **Recent deliveries** and redelivery with the same checks to `routers/web/shared/app/webhook.go`, `templates/app/settings/` and `routers/web/web.go` (FR-043)

**Checkpoint**: Events follow consent and stop with it.

---

## Phase 9: User Story 7 - Change an app with owner consent (Priority: P2)

**Goal**: Owners are told what an app's change means and decide on additions.

**Independent Test**: Install a read-only app, add a write permission, and confirm that new tokens stay read-only until the owner approves.

### Tests for User Story 7

- [X] T087 [P] [US7] Integration test in `tests/integration/app_consent_test.go`: notification and email to all owners, tokens unchanged until approval, decline and later approval, stale revision rejected on web and API, reductions notify without needing approval, **Updated** marks

### Implementation for User Story 7

- [X] T088 [US7] Add notification sources for changed permissions and app requests, creation for all owners of an account, and handling of entries without a repository in `models/activities/notification.go`, `models/activities/notification_list.go`, `services/convert/notification.go` and `templates/user/notification/notification_div.tmpl` (R-19). Constraints: data-model.md → `notification.app_id`, `notification.app_account_id`
- [X] T089 [P] [US7] Add the email with the differences in `services/mailer/mail_app.go`, `templates/mail/app/permissions_changed.tmpl` and `templates/mail/app/permissions_changed.devtest.yml`
- [X] T090 [US7] Implement the difference, approve and decline in `services/app/consent.go` under the per-app lock with audit events, and notify the owners of affected installations from `services/app/app.go` after commit (FR-016, FR-017). Constraints: data-model.md → `app_installation.reviewed_revision`, `app_installation.reviewed_snapshot`
- [X] T091 [US7] Show differences and **Updated** marks, with **Approve** and **Decline**, in `routers/web/shared/app/installation.go` and `templates/app/installation/`; reload the page when the revision is stale
- [X] T092 [US7] Add `POST {base}/{id}/approve` in `routers/api/v1/app/manage.go`, fill `pending_permissions` and `pending_events` in `services/convert/app.go`, and send the `permissions_approved` lifecycle event if story 6 is present

**Checkpoint**: No installation gains anything without a recorded approval (SC-007).

---

## Phase 10: User Story 8 - Create an app from a manifest (Priority: P2)

**Goal**: An external website submits a manifest; one confirmation creates the app, and a one-time code delivers its credentials.

**Independent Test**: Submit a manifest from another website, confirm, exchange the code, and authenticate with the returned key.

### Tests for User Story 8

- [X] T093 [P] [US8] Table-test every key and problem of [manifest.md](contracts/manifest.md) in `services/app/manifest_test.go`
- [X] T094 [P] [US8] Test the logo fetcher in `services/app/logo_test.go`: redirect to a denied address without a request to it, same message for denied and unresolvable names, slow and oversized bodies, SVG, six redirects, excerpt only for a direct public address
- [X] T095 [P] [US8] Integration test in `tests/integration/app_manifest_test.go`: the cross-site POST stores nothing and keeps the session, continuing after sign-in, a draft bound to its user and used once, `redirect_url` keeping its query, exactly one winner of concurrent exchanges, expiry erasing the private key and removing the public key

### Implementation for User Story 8

- [X] T096 [P] [US8] Implement manifest parsing, normalization and problems per field in `services/app/manifest.go` (FR-046)
- [X] T097 [P] [US8] Export a public-address helper in `modules/egress/policy/policy.go`, and add download by URL with the limits and diagnostics of R-17 to `services/app/logo.go` (FR-048 to FR-050)
- [X] T098 [US8] Implement drafts, creation from a draft, and exchange, each consumed by a conditional update or delete, in `services/app/manifest_flow.go` (R-16, FR-047). Constraints: data-model.md → `app_manifest.draft_hash`, `app_manifest.content`, `app_manifest.logo`, `app_manifest.code_hash`, `app_manifest.private_key_encrypted`, `app_manifest.expires_unix`
- [X] T099 [US8] Add the three steps in `routers/web/app/manifest.go`: the sessionless public POST registered before the session middleware in `routers/web/web.go` with a 64 KiB limit, the same-origin POST, and **Create app**; templates `templates/app/manifest_continue.tmpl` and `templates/app/manifest_confirm.tmpl`; automatic repost in `web_src/js/features/app.ts`
- [X] T100 [US8] Add `POST /app-manifests/{code}/conversions` in `routers/api/v1/app/manifest.go` with its object, route and Swagger response; keep the code out of logs
- [X] T101 [US8] Extend `services/app/cleanup.go` to erase expired codes with their private and public keys, and expired drafts with their logos (FR-051)
- [X] T102 [US8] Accept a logo URL in the app form in `routers/web/shared/app/app.go` and `templates/app/settings/`, with the same diagnostics
- [X] T103 [US8] Add the manifest confirmation e2e test to `tests/e2e/app.test.ts`

**Checkpoint**: An app is created with one confirmation and no copied credentials (SC-002).

---

## Phase 11: User Story 9 - See and request apps on a repository (Priority: P3)

**Goal**: Repository admins see covering apps and ask owners for others.

**Independent Test**: As a repository admin, view the **Apps** tab and submit a request; confirm that owners are notified.

- [X] T104 [P] [US9] Integration test in `tests/integration/app_repo_test.go`: covering installations listed, request notifies owners once, repeating it does not notify again, nothing is installed, private apps cannot be requested, dismissing and installing remove the request
- [X] T105 [US9] Implement creating, dismissing and fulfilling requests with an audit event in `services/app/request.go`; call fulfilment from `services/app/installation.go`; notify with the source of T088. Constraints: data-model.md → `app_request.app_id`, `app_request.account_id`, `app_request.repo_id`
- [X] T106 [US9] Add the **Apps** tab in `routers/web/repo/setting/app.go`, `templates/repo/settings/apps.tmpl`, `templates/repo/settings/navbar.tmpl` and `routers/web/web.go`
- [X] T107 [US9] List pending requests with **Install** and **Dismiss** in `routers/web/shared/app/installation.go` and `templates/app/installation/`

**Checkpoint**: Repository admins have visibility without gaining control.

---

## Phase 12: User Story 10 - Let bots work with protected branches and required statuses (Priority: P3)

**Goal**: Bots can be allowlisted without the entry ever granting access.

**Independent Test**: Add a bot to an allowlist, push with its token, then uninstall the app and confirm that the entry has no effect.

- [X] T108 [P] [US10] Integration test in `tests/integration/app_protection_test.go`: allowlisted push succeeds, refusal without contents write or coverage or while suspended, merge needs both permissions, a posted status satisfies a required check, a bot approval does not count, uninstall and transfer remove the entry, an uncovered bot is neither offered nor accepted
- [X] T109 [US10] Accept bots of covering, active installations in `updateUserWhitelist` and the allowlist checks in `models/git/protected_branch.go`; offer them in `routers/web/repo/setting/protected_branch.go` and accept them in `routers/api/v1/repo/branch.go` (FR-052)
- [X] T110 [US10] Remove the bot from the push, merge and bypass allowlists of the affected repositories on uninstall in `services/app/suspend.go` and on transfer in `services/repository/transfer.go` (FR-053)

**Checkpoint**: Release and merge bots work under branch protection.

---

## Phase 13: User Story 11 - Administer apps on the instance (Priority: P3)

**Goal**: Site administrators oversee all apps and control who may register them.

**Independent Test**: Turn off user registration and confirm that existing apps work while new personal apps are refused.

- [X] T111 [P] [US11] Integration test in `tests/integration/app_admin_test.go`: `ALLOW_USER_APPS = false` refuses personal but not organization apps, also through a manifest; `ENABLED = false` refuses every credential and sends no events, and enabling restores them; list contents; metrics
- [X] T112 [US11] Extend the page of T067 with search, owner, visibility, installation count, state and the deactivated-owner flag in `routers/web/admin/apps.go` and `templates/admin/app/list.tmpl`, and add `GET /admin/apps` in `routers/api/v1/admin/app.go` (FR-056)
- [X] T113 [P] [US11] Add app and installation counts in `modules/metrics/collector.go` and `models/activities/statistic.go`, and process counters for issued tokens and delivery results in `services/app/token.go` and `services/webhook/deliver.go` (R-19, FR-061)
- [X] T114 [US11] Hide app pages and navigation, and answer 404 on app routes, when the feature is off in `routers/web/web.go` and `routers/api/v1/api.go`

**Checkpoint**: All stories work.

---

## Phase 14: Polish & Cross-Cutting Concerns

- [X] T115 [P] Prepare the companion documentation pull request text (configuration keys, app developer guide, verifying `installation_id` through the API, registering shared apps under an organization) in `specs/001-gitea-apps/documentation.md` for the separate documentation repository; publishing it needs a maintainer
- [X] T116 Check the security-critical points 1–8 of `specs/001-gitea-apps/plan.md` against the code, naming the test that covers each; add missing tests in `tests/integration/`
- [X] T117 Check that every audit action in data-model.md is recorded, visible to the affected account's owners and free of secrets, extending `tests/integration/admin_audit_test.go`
- [X] T118 Run the existing OAuth2, access token, deploy token and webhook tests unchanged (SC-011), and the migration tests on SQLite, MySQL, PostgreSQL and MSSQL, using the targets in `Makefile`
- [X] T119 Run all of `specs/001-gitea-apps/quickstart.md`, measuring the delay to the first delivery (SC-008), and fix what differs
- [X] T120 Resolve any remaining **PRD-check** markers in `specs/001-gitea-apps/` before release, or list them for product and engineering together with the spec's nine changes to the PRD

---

## Dependencies & Execution Order

### Phases

```text
Setup → Foundational → US1 → US2 → US3 → US4 (MVP)
                                          ├─→ US5
                                          ├─→ US6
                                          ├─→ US7 ─→ US9
                                          ├─→ US8
                                          ├─→ US10
                                          └─→ US11
                                      all ─→ Polish
```

- **US1 to US4 are sequential**: a token needs an installation, which needs an app; stopping needs something to stop.
- **US5, US6, US7, US8, US10 and US11** need only the MVP and can proceed in any order.
- **US9** needs the notification support of US7 (T088).
- **Small links**: T092 sends an event only if US6 is done, otherwise US6 adds it in T085. T111 checks manifests and events only for the stories already present.

### Within a story

- Write the listed tests first and see them fail. e2e tests follow the pages they use.
- Models, then services, then API and web.
- Task IDs are in execution order.

### Shared files

`routers/api/v1/api.go`, `routers/web/web.go`, `modules/structs/app.go`, `services/convert/app.go`, `web_src/js/features/app.ts` and `services/app/cleanup.go` are changed by several stories. Tasks touching them within a story are not marked [P], unless no neighbor touches the same file. Stories developed in parallel must expect small merge conflicts there.

## Parallel Examples

- **Setup**: T003 and T004
- **Foundational**: T006–T011 after T005; then T020, T021, T025, T026 and T029 beside the resolver work
- **US1**: T030 and T031; then T033, T034, T035 and T039
- **US2**: T041; T047 beside T048
- **US3**: T050, T051 and T052; afterwards T055 (packages) beside T061 (merge) by agreement on `api.go`
- **US4**: T068 and T069 beside T066
- **US5**: T072; T076 beside T074
- **US6**: T080 and T081
- **US7**: T087; T089 beside T088
- **US8**: T093, T094 and T095; then T096 and T097
- **US9 to US11**: T104, T108 and T111, one per story; T113 beside T112

```text
Task: "Create the app_key model in models/app/key.go"
Task: "Create the app_installation models in models/app/installation.go"
Task: "Create the app_installation_token models in models/app/installation_token.go"
```

## Implementation Strategy

### MVP first

1. Setup and Foundational, merged with the feature off.
2. US1, US2, US3 and US4, each merged separately, still off by default.
3. T070 turns the feature on by default. **Stop and validate** with sections 1–3 of [quickstart.md](quickstart.md).

This is the minimum to finish before the feature freeze on 5 February 2027.

### Incremental delivery

US5 and US6 bring the most value to design partners, then US7 and US8, then US9 to US11. Each can be released or postponed alone, except US9, which needs US7.
