---

description: "Task list for Gitea Apps"
---

# Tasks: Gitea Apps

**Input**: Design documents from `/specs/001-gitea-apps/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included, because the [test strategy](plan.md#test-strategy) requires them: table-driven unit tests, one integration test per user story, and a regression test for each [bypass](plan.md#existing-behavior-that-would-bypass-app-limits). Keep them few and fast, as `AGENTS.md` asks.

**Organization**: Tasks are grouped by user story, in the priority order of spec.md.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with its neighbors once its stated dependencies are done, because it touches different files
- **[Story]**: The user story the task belongs to
- `R1` to `R20` are decisions in [research.md](research.md); `FR-n` are requirements in [spec.md](spec.md)
- Field names such as `app.slug` refer to the table and field of that name in [data-model.md](data-model.md), which holds the constraints

## Rules for every task

- Read the guides in `docs/` for the area first, as `AGENTS.md` requires.
- **Import direction**: `models/app` must not import `models/repo`, `models/organization` or `models/perm/access`, because they import it. `models/auth` must not import `models/user` or `models/app`. `services/app` must not import `services/user`, `services/org`, `services/repository` or `services/auth`, because they call it. `services/webhook` uses only `models/app`, so that `services/app` can call it.
- **Ownership checks** use the helper of T021, which has no site-administrator bypass (R18).
- **API tasks** put types in `modules/structs/app.go`, register them in `routers/api/v1/swagger/app.go`, and finish with `make generate-swagger`.
- **Interface tasks** add their text to `options/locale/locale_en-US.json`. That file, `routers/web/web.go` and `routers/api/v1/api.go` are shared, so tasks touching them are not marked [P].
- **Audit**: define the user and organization actions of [configuration.md](contracts/configuration.md#audit-actions) in `models/audit/action.go` and their `ScopedActions` in `services/audit/scoped.go`. Never record secrets, keys or tokens.
- Run `make fmt` and the matching linter before finishing a task.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration, with the feature off until the last phase

- [X] T001 Confirm in `modelmigration/migrations.go` that 369 is still the last migration; if not, renumber 370 and 371 in `specs/001-gitea-apps/data-model.md` and in this file
- [X] T002 Add `[apps]` settings with limits, startup warnings and startup errors from `contracts/configuration.md` (FR-065) in `modules/setting/app.go`, load them in `modules/setting/setting.go`, and cover the limits in `modules/setting/app_test.go`. `ENABLED` defaults to `false` until T128
- [X] T003 [P] Document `[apps]` and `[cron.cleanup_apps]` in `custom/conf/app.example.ini` as in `contracts/configuration.md`, with `ENABLED = false` until T128
- [X] T004 [P] Add a per-request cache group for app state in `modules/cachegroup/cachegroup.go` (R2)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, permission and event vocabulary, credential kinds, and bot accounts

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 [P] Implement permission categories, levels, validation, per-category minimum, difference (added, reduced) and category-to-unit mapping from `contracts/permissions.md` in `models/app/permission.go`, with a table-driven test in `models/app/permission_test.go` (FR-021)
- [X] T006 [P] Implement the subscribable event names and the mapping from existing hook event types to subscription and required permission from `contracts/webhooks.md` in `models/app/event.go`, with a table-driven test in `models/app/event_test.go` (FR-044)
- [X] T007 Create migration 370 for the nine new tables, with every index and unique constraint of data-model.md, in `modelmigration/v29/v370.go` and register it in `modelmigration/migrations.go`
- [X] T008 Create migration 371 for the columns under "Changed tables" in data-model.md, using `SyncWithOptions` with `IgnoreDropIndices`, in `modelmigration/v29/v371.go`; register it in `modelmigration/migrations.go` and test both migrations in `modelmigration/v29/v371_test.go`
- [X] T009 Add the same columns to the model structs, with constraints per data-model.md `oauth2_application.app_id`, `webhook.app_id`, `hook_task.app_installation_id`, `hook_task.repo_id`, `issue.via_app_id`, `comment.via_app_id`, `review.via_app_id`, `release.via_app_id`, `notification.app_id`, `notification.app_account_id` and `notification.app_reason`, in `models/auth/oauth2.go`, `models/webhook/webhook.go`, `models/webhook/hooktask.go`, `models/issues/issue.go`, `models/issues/comment.go`, `models/issues/review.go`, `models/repo/release.go` and `models/activities/notification.go`
- [X] T010 [P] Exclude app webhooks (`app_id = 0`) from all five system and default webhook queries in `models/webhook/webhook_system.go`, with a regression test in `models/webhook/webhook_system_test.go` (R12; depends on T009)
- [X] T011 [P] Exclude app credentials (`app_id = 0`) from OAuth2 application listing, editing, secret regeneration and deletion in `models/auth/oauth2.go`, `routers/api/v1/user/app.go` and `routers/web/user/setting/oauth2_common.go`, with a regression test in `models/auth/oauth2_test.go` (R10; depends on T009)
- [X] T012 [P] Add the `app-installation`, `app-user` and `app-assertion` doer data kinds with encoding, decoding and typed accessors in `models/user/user_extdata.go`. In `GetDoerPermissionUser` (`models/user/user_system.go`) dispatch on the prefix, reject unknown prefixes and expired app credentials, and clear `IsAdmin` for `app-user`. Test in `models/user/user_extdata_test.go` (R1)
- [X] T013 Make every app doer kind resolve to no access in `GetDoerRepoPermission` and `GetIndividualUserRepoPermission` (`models/perm/access/repo_permission.go`) and in `DoerTokenAllowsRepo` and `DoerTokenRepoCond` (`models/repo/repo_list.go`), so that credentials fail closed until T047 and T093 add their rules (depends on T012)
- [X] T014 [P] Add creation of the `<slug>[bot]` user, `IsAppBot()` and deactivation as a deleted-app identity in `models/user/user_app_bot.go`, keeping name uniqueness and leaving seat counts unchanged, with a test in `models/user/user_app_bot_test.go` (R9, FR-004, SC-010)
- [X] T015 Refuse, for app bots, password, email, rename, type change and separate deletion in `services/user/update.go`, `services/user/email.go`, `services/user/user.go`; sign-in and impersonation in `services/auth/signin.go` and `services/auth/impersonate.go`; SSH and GPG keys in `models/asymkey/ssh_key.go` and `models/asymkey/gpg_key_add.go`; and personal tokens in the callers of `NewAccessToken`, `routers/api/v1/user/app.go`, `cmd/admin_user_create.go` and `cmd/admin_user_generate_access_token.go`, since `models/auth` cannot see users (depends on T014)
- [X] T016 Refuse app bots as team members in `services/org/team.go` and as collaborators in `services/repository/collaboration.go`, and test all refusals of T015 and T016 as one table in `tests/integration/app_bot_test.go` (FR-005; depends on T015)

**Checkpoint**: Migrations run on all four databases and app credentials have no access anywhere

---

## Phase 3: User Story 1 - Register an app (Priority: P1) 🎯 MVP

**Goal**: A user or organization owner registers an app, receives its credentials and a key, and the app can identify itself.

**Independent Test**: Register an app, generate a key, call `GET /api/v1/app` with an assertion signed by it, and confirm that the bot account exists.

### Tests for User Story 1

> Write these first and see them fail

- [X] T017 [P] [US1] Unit test for assertion checks (algorithm, missing, expired, future and too long times, clock skew, another app's key, deleted key) in `services/app/assertion_test.go` (FR-009, FR-010)
- [X] T018 [P] [US1] Integration test `TestAppRegistration` following quickstart scenario 1, with the fixture shared by all stories in `tests/integration/app_helper_test.go`, in `tests/integration/app_registration_test.go`. Cover non-owner refusal, owner limit, third key, private key shown once, identical 401 for a foreign app, and assertions refused outside app routes

### Implementation for User Story 1

- [X] T019 [P] [US1] Create the `App` model in `models/app/app.go` with constraints per data-model.md `app.owner_id`, `app.slug`, `app.name`, `app.bot_user_id`, `app.oauth2_application_id`, `app.is_public`, `app.permissions`, `app.events`, `app.revision` and `app.suspended_unix`. Add the usable check, lookups and owner listing
- [X] T020 [P] [US1] Create the `Key` model in `models/app/key.go` with constraints per data-model.md `app_key.app_id`, `app_key.public_key`, `app_key.fingerprint` and `app_key.last_used_unix`
- [X] T021 [US1] Implement address, callback, permission, event and slug validation per the Validation section of data-model.md, for `app.homepage_url`, `app.slug`, `app.permissions` and `app.events`, in `services/app/validate.go`, with a table-driven test in `services/app/validate_test.go`. Add the ownership helper in `services/app/owner.go`: the user, or a current organization owner, without administrator bypass (FR-003, FR-006, R18; depends on T019)
- [X] T022 [US1] Implement app creation in `services/app/app.go`: slug derived from the name, owner limit under a `globallock`, and app, bot, confidential `oauth2_application` row and `webhook` row created in one transaction, returning the secrets once (FR-001, FR-002, FR-007; depends on T021)
- [X] T023 [US1] Implement update and deletion in `services/app/app.go`. Update refuses added permissions and events until T073; the slug never changes. Deletion removes keys, OAuth2 application, grants and webhook, and deactivates the bot (depends on T022)
- [X] T024 [US1] Implement key generation (RSA 2048, at most two under a `globallock`, private key returned and never stored), key deletion, and client and webhook secret regeneration in `services/app/key.go` (FR-007, FR-008; depends on T020, T022)
- [X] T025 [US1] Implement assertion verification in `services/app/assertion.go`: read `iss` untrusted, verify only with that app's active keys, apply the time checks of R8, and return one identical error for every failure (FR-009, FR-010; depends on T020)
- [X] T026 [US1] Add the assertion authentication method in `services/auth/app_assertion.go`, and a pre-middleware marker in `routers/api/v1/api.go` that makes `apiAuth` run only this method on app routes and never elsewhere (FR-011; depends on T025)
- [X] T027 [US1] Refuse deleting a user or organization that owns apps, and delete the apps on purge, in `services/user/user.go` and `services/org/org.go`; show the reason in `routers/web/user/setting/account.go` and `routers/web/org/setting.go` (depends on T023)
- [X] T028 [US1] Add audit actions for app creation, change (names of changed fields), deletion, keys and secrets, and record them in `services/app/app.go` and `services/app/key.go` (FR-066; depends on T024)
- [X] T029 [US1] Add the App and key types in `modules/structs/app.go`, conversion in `services/convert/app.go`, and `GET /app` in `routers/api/v1/app/app.go` (depends on T026)
- [X] T030 [US1] Add the owner endpoints `{base}/apps`, `/keys`, `/client_secret` and `/webhook_secret` for users and organizations in `routers/api/v1/app/owner.go`, refusing app tokens (FR-006, FR-064; depends on T024, T029)
- [X] T031 [US1] Add the pages listing and creating apps, with form in `services/forms/app_form.go`, handlers in `routers/web/app/settings.go`, and templates in `templates/app/list.tmpl` and `templates/app/new.tmpl`; link them in `templates/user/settings/navbar.tmpl` and `templates/org/settings/navbar.tmpl` (depends on T022)
- [X] T032 [US1] Add the edit page with profile, permissions, keys, secrets and deletion in `routers/web/app/settings.go` and `templates/app/edit.tmpl`. Generating a key answers with the private key as a file download (depends on T024, T031)

**Checkpoint**: Quickstart scenario 1 passes

---

## Phase 4: User Story 2 - Install an app on chosen repositories (Priority: P1)

**Goal**: An account owner reviews an app and installs it on all or selected repositories.

**Independent Test**: Install on selected repositories and confirm that the installation page, the repository's coverage and the app's own list of installations agree. The repository **Apps** tab is added in US9, so until then use `GET /repos/{owner}/{repo}/app-installations` (T042).

### Tests for User Story 2

- [X] T033 [P] [US2] Integration test `TestAppInstallation` in `tests/integration/app_installation_test.go`: owner-only, private app gives 404, foreign and unknown repositories give the same error, *All repositories* covers a later repository, second install leads to the first, outdated revision refused, redirect only to a registered callback with `installation_id`, removing the last selected repository leaves none

### Implementation for User Story 2

- [X] T034 [P] [US2] Create the `Installation` and `InstallationRepo` models and coverage functions taking repository and owner IDs in `models/app/installation.go`, with constraints per data-model.md `app_installation.app_id`, `app_installation.account_id`, `app_installation.repository_selection`, `app_installation.permissions`, `app_installation.events`, `app_installation.reviewed_revision`, `app_installation.token_generation`, `app_installation.suspended_unix`, `app_installation_repo.id`, `app_installation_repo.installation_id` and `app_installation_repo.repo_id`; test coverage in `models/app/installation_test.go`
- [X] T035 [US2] Implement install in `services/app/installation.go`: current ownership, private app rule, one installation per account, submitted revision equal to `app.revision` (data-model.md), and approved set equal to the set shown (FR-013, FR-014, FR-016, FR-017; depends on T034)
- [X] T036 [US2] Implement changing the repository selection and uninstalling in `services/app/installation.go`, keeping selected rows when switching to *All repositories* (R7), and uninstall everywhere when the app is deleted (depends on T035)
- [X] T037 [US2] Remove selection rows when a repository is deleted or transferred in `services/repository/delete.go` and `services/repository/transfer.go`, and uninstall when the account is deleted in `services/user/user.go` and `services/org/org.go` (depends on T036)
- [X] T038 [US2] Add audit actions for installing, uninstalling and repository changes, and record them in `services/app/installation.go` (FR-066; depends on T036)
- [X] T039 [US2] Add the Installation type in `modules/structs/app.go`, conversion in `services/convert/app.go`, and `GET /app/installations` and `/app/installations/{id}` in `routers/api/v1/app/app.go`, with 404 for another app's installation (FR-012; depends on T035)
- [X] T040 [US2] Add the owner endpoints `{base}/app-installations` (list, install, show, change, uninstall) in `routers/api/v1/app/installation.go`, with the 404 and 409 answers of `contracts/rest-api.md` (depends on T036, T039)
- [X] T041 [US2] Add `GET /apps/{slug}` in `routers/api/v1/app/app.go`, hiding private apps unless owned or installed by the caller's account, and showing `installations_count` only to the owner and site administrators (FR-062; depends on T039)
- [X] T042 [US2] Add `GET /repos/{owner}/{repo}/app-installations` for repository admins in `routers/api/v1/app/repo.go` (FR-063; depends on T039)
- [X] T043 [US2] Create the shared permission review template in `templates/app/permission_review.tmpl`: owner, every permission and event in plain language, and the texts required by `contracts/permissions.md`, including workflow files for *contents: write* (FR-015)
- [X] T044 [US2] Add the app page and the install page in `routers/web/app/install.go`, `templates/app/view.tmpl` and `templates/app/install.tmpl`: only accounts the user owns, repository selection with the existing `initSearchRepoBox` component, and the redirect rules of `contracts/web-ui.md` (FR-020; depends on T035, T043)
- [X] T045 [US2] Add the installed-apps list and installation page, with repository changes and uninstall, in `routers/web/app/installation.go`, `templates/app/installation_list.tmpl` and `templates/app/installation.tmpl`; link them in `templates/user/settings/navbar.tmpl` and `templates/org/settings/navbar.tmpl` (depends on T036, T043)

**Checkpoint**: Apps can be installed and removed; no access exists yet

---

## Phase 5: User Story 3 - The app works with short-lived tokens as its bot (Priority: P1)

**Goal**: The app obtains a token for an installation and uses it, within its limits, on the API, Git, LFS and packages.

**Independent Test**: With an installation on one of two private repositories, a token works on every surface for that repository and on none for the other.

**⚠️ Merge gate**: Do not merge T049, which issues tokens, before Phase 6 is ready.

### Tests for User Story 3

- [X] T046 [P] [US3] Integration test `TestAppInstallationToken` following quickstart scenario 2 in `tests/integration/app_token_test.go`: API, Git, LFS, a package registry and downloads for a covered and an uncovered repository; narrowed and excessive requests; expiry; revocation; another app's installation; settings and account routes refused; content authored by the bot; an issue author without write level cannot edit

### Implementation for User Story 3

- [X] T047 [US3] Create the `InstallationToken` model and per-request loading of token, installation, app and owner in `models/app/token.go`, with constraints per data-model.md `app_installation_token.installation_id`, `app_installation_token.token_hash`, `app_installation_token.generation`, `app_installation_token.permissions`, `app_installation_token.scope`, `app_installation_token.max_installation_repo_id`, `app_installation_token.repo_ids` and `app_installation_token.expires_unix`. Compute effective access per data-model.md, and apply it to installation tokens in `models/perm/access/repo_permission.go`: `read` base on covered repositories, an explicit mode for every unit, no anonymous modes (R2, FR-028, FR-031)
- [X] T048 [US3] Cover T047 with a table over scope, coverage, category, level, generation, expiry and suspension in `models/perm/access/app_permission_test.go`, and add the matching repository conditions to `DoerTokenAllowsRepo` and `DoerTokenRepoCond` in `models/repo/repo_list.go` (depends on T047)
- [X] T049 [US3] Implement issuing, with narrowing refused as a whole, one message for uncovered and nonexistent repositories, and the configured lifetime, plus revocation, in `services/app/token.go`; record both in the audit log (FR-025 to FR-027, FR-030, FR-066; depends on T047)
- [X] T050 [US3] Add the shared `gta_` verifier in `services/auth/app_token.go` and call it from `services/auth/oauth2.go` and `Basic.VerifyAuthToken` in `services/auth/basic.go`; refuse invalid prefixed values outright and never accept them in the query string (R5; depends on T047)
- [X] T051 [US3] Give every caller of `GetDoerTokenScope` an explicit app branch in `services/auth/basic.go`, `services/context/permission.go`, `routers/api/packages/api.go`, `routers/api/v1/api.go`, `routers/api/v1/repo/release.go`, `routers/api/v1/user/app.go`, `routers/web/goget.go`, `routers/web/auth/oauth2_provider.go`, `routers/web/repo/githttp.go` and `routers/web/user/setting/applications.go` (R1; depends on T050)
- [X] T052 [US3] Create the route policy table from `contracts/permissions.md` and its default-deny middleware in `routers/api/v1/app_policy.go`; register it with `AfterRouting` after authentication, and recheck in `repoAssignment` in `routers/api/v1/api.go`. Choose the category from the target for issue and comment routes, and apply the *statuses* and *pulls* rules of R3 (FR-022, FR-061; depends on T051)
- [X] T053 [US3] Test in `routers/api/v1/app_policy_test.go` that every policy entry matches a registered route and that the allowed routes equal the reviewed list (depends on T052)
- [X] T054 [US3] Add the `AllowAppToken` marker and refuse app doers elsewhere in `AuthMiddleware` in `routers/web/web.go`, applying it only to the routes named in R4, with the category checks of `contracts/permissions.md` in `routers/web/repo/attachment.go` and `routers/web/repo/githttp.go` (depends on T051)
- [X] T055 [US3] Treat the installation's own account as visible to its token in `HasOrgOrUserVisible` in `models/organization/org.go` (R2; depends on T047)
- [X] T056 [US3] Limit organization member routes to the installation's account in `routers/api/v1/org/member.go` (FR-024; depends on T052, T055)
- [X] T057 [P] [US3] Require *pull requests: write* from app doers for `refs/for/*` in `assertCanCreatePullRequest` in `routers/private/hook_pre_receive.go` (depends on T047)
- [X] T058 [US3] Refuse push-to-create for app doers in `routers/web/repo/githttp.go`, and check that LFS requests, LFS JWTs and the hooks keep the app credential in `services/lfs/server.go` and `routers/private/internal_repo.go` (depends on T054)
- [X] T059 [P] [US3] Refuse `merge_when_checks_succeed` for app doers in `routers/api/v1/repo/pull.go`, and in `services/automerge/automerge.go` as the shared guard (R5; depends on T047)
- [X] T060 [P] [US3] Store the doer data in the Container and Conan registry JWT and expire it no later than the source token in `services/packages/auth.go` and `routers/api/packages/auth.go`, with a test in `services/packages/auth_test.go` (FR-029; depends on T047)
- [X] T061 [US3] Add a repository restriction carried in the context to the lookups named in R6 in `models/packages/package.go`, `models/packages/package_version.go`, `models/packages/package_file.go`, `models/packages/package_blob.go` and `models/packages/container/search.go`, with one test per lookup in `models/packages/package_restriction_test.go` (FR-023)
- [X] T062 [US3] Set that restriction and the app's access level in `packageAssignment` and `determineAccessMode` in `services/context/package.go`; opt out where registries rebuild internal indexes in `services/packages/alpine`, `services/packages/arch`, `services/packages/debian` and `services/packages/rpm`; refuse reading those indexes, creating, and unlinking packages, and linking to uncovered repositories, for selected installations in `routers/api/packages` and `routers/api/v1/packages/package.go` (depends on T051, T061)
- [X] T063 [US3] Test each registry family with a covered, an uncovered and an unlinked package in `tests/integration/app_packages_test.go` (depends on T060, T062)
- [X] T064 [US3] Add `POST /app/installations/{id}/access_tokens`, `GET /installation/repositories` and `DELETE /installation/token` in `routers/api/v1/app/token.go`, with the statuses of `contracts/rest-api.md` (depends on T049, T052)
- [X] T065 [US3] Register the hourly `cleanup_apps` task in `services/cron/tasks_extended.go`, removing expired installation tokens through `services/app/cleanup.go` (depends on T049)

**Checkpoint**: Quickstart scenario 2 passes

---

## Phase 6: User Story 4 - Stop an app immediately (Priority: P1)

**Goal**: Suspending or uninstalling ends all access at the next request.

**Independent Test**: Obtain a working token, suspend, and confirm the next request on every surface is refused. User-to-server tokens are checked in T090, once they exist.

### Tests for User Story 4

- [X] T066 [P] [US4] Integration test `TestAppSuspension` following quickstart scenario 3 in `tests/integration/app_suspension_test.go`: every surface before and after suspension, including a registry JWT; old tokens stay invalid after unsuspending; uninstall; instance-wide suspension that owners cannot lift; a token issued concurrently with suspension is invalid

### Implementation for User Story 4

- [X] T067 [US4] Implement suspend and unsuspend for an installation in `services/app/suspension.go`: raise `app_installation.token_generation` (data-model.md) and delete tokens in one transaction, and record audit actions (FR-032, FR-033; depends on T049)
- [X] T068 [US4] Implement instance-wide suspend and unsuspend in `services/app/suspension.go`, raising the generation of every installation without changing account-level suspension, with `system:app:*` audit actions (FR-034; depends on T067)
- [X] T069 [US4] On uninstall, delete tokens and remove the bot from branch-protection allowlists of the account's repositories in `services/app/installation.go`; on transfer, remove bots of the old account's apps in `services/repository/transfer.go` (FR-036; depends on T067)
- [X] T070 [US4] Add `PUT` and `DELETE` for `{base}/app-installations/{id}/suspended` in `routers/api/v1/app/installation.go` and for `/admin/apps/{id}/suspended` in `routers/api/v1/admin/app.go` (depends on T068)
- [X] T071 [US4] Add **Suspend**, with one confirmation, and **Unsuspend** to the installation page in `routers/web/app/installation.go` and `templates/app/installation.tmpl`, showing instance-wide suspension as not reversible by the owner (SC-005; depends on T067)

**Checkpoint**: Quickstart scenario 3 passes; Phases 5 and 6 can be merged

---

## Phase 7: User Story 5 - Owners approve an app's growing access (Priority: P1)

**Goal**: Added access waits for an owner; reduced access applies at once.

**Independent Test**: Raise a permission and confirm that new tokens stay read-only until an owner approves.

### Tests for User Story 5

- [X] T072 [P] [US5] Integration test `TestAppPermissionChange` following quickstart scenario 4 in `tests/integration/app_permission_change_test.go`: pending, approve, decline then approve, outdated revision refused, reduction applied to an issued token, raising again needs approval again, notification and email sent

### Implementation for User Story 5

- [X] T073 [US5] Allow added permissions and events in `services/app/app.go`: increase `app.revision` for additions, and lower every installation's `app_installation.permissions` and `app_installation.events` for reductions in the same transaction (all per data-model.md). Remove the refusal from T023 (R11, FR-017, FR-018)
- [X] T074 [US5] Implement the derived pending change, approve and decline in `services/app/review.go`, checking the submitted revision and setting `app_installation.reviewed_revision` (data-model.md), with an audit action for approval and a unit test in `services/app/review_test.go` (SC-007; depends on T073)
- [X] T075 [US5] Add `NotificationSourceApp` without a repository to creation, loading, access filtering and links in `models/activities/notification.go` and `models/activities/notification_list.go`, with a test in `models/activities/notification_test.go` (R16)
- [X] T076 [US5] Render app notifications in `routers/web/user/notification.go`, `templates/user/notification/notification_div.tmpl` and `services/convert/notification.go` (depends on T075)
- [X] T077 [US5] Add emails to active, individual owners in `services/mailer/mail_app.go` and `templates/mail/app/notice.tmpl`, with preview data in `templates/mail/app/notice.devtest.yml`
- [X] T078 [US5] Notify owners of every installation in `services/app/notify.go` when permissions or events change, a public app becomes private, or the app owner is deactivated or barred from signing in; call the last from `services/user/update.go` (FR-019; depends on T073, T076, T077)
- [X] T079 [US5] Add `POST {base}/app-installations/{id}/review` and the owner-only `pending` object in `routers/api/v1/app/installation.go` and `services/convert/app.go` (depends on T074)
- [X] T080 [US5] Show pending changes marked **Updated** with **Approve** and **Decline** in `routers/web/app/installation.go` and `templates/app/installation.tmpl`, and enable raising access in `templates/app/edit.tmpl` (depends on T074)

**Checkpoint**: Quickstart scenario 4 passes; all P1 stories are complete

---

## Phase 8: User Story 6 - Receive one event stream (Priority: P2)

**Goal**: One signed stream per app, limited to what each installation covers and approved.

**Independent Test**: Push to a covered and an uncovered repository; exactly one signed delivery arrives, for the covered one.

### Tests for User Story 6

- [X] T081 [P] [US6] Integration test `TestAppWebhooks` following quickstart scenario 5 in `tests/integration/app_webhook_test.go`: signature and `installation` object, missing permission, suspension between queueing and sending, redelivery refused, lifecycle events without subscription, member events, dispatch when no ordinary webhook exists or one fails

### Implementation for User Story 6

- [X] T082 [US6] Implement selection of matching installations and the checks listed in `contracts/webhooks.md`, with their exceptions, in `models/app/dispatch.go`, with a table-driven test in `models/app/dispatch_test.go` (FR-045)
- [X] T083 [US6] Add the `installation`, `installation_repositories` and `member` types in `modules/webhook/type.go`, outside `AllEvents()`, and their payloads in `modules/structs/hook.go`
- [X] T084 [US6] Dispatch to apps in `services/webhook/app.go`, adding the `installation` object to payloads and setting `hook_task.app_installation_id` and `hook_task.repo_id` (data-model.md); call it from `PrepareWebhooks` in `services/webhook/webhook.go` before the early return and regardless of other webhooks' errors (FR-046; depends on T082, T083)
- [X] T085 [US6] Recheck before every send in `Deliver` in `services/webhook/deliver.go`, recording dropped events as not sent with the reason, and add the `integration` target type header (FR-035, FR-047, FR-049; depends on T084)
- [X] T086 [US6] Send lifecycle events from install, uninstall, suspension, approval and repository changes in `services/app/installation.go`, `services/app/suspension.go` and `services/app/review.go`, and `installation_repositories` when a covered repository is deleted or transferred in `services/repository/delete.go` and `services/repository/transfer.go` (FR-048; depends on T084)
- [X] T087 [US6] Send member events, to apps only, when a user joins or leaves an organization in `services/org/team.go` and `services/org/user.go` (depends on T084)
- [X] T088 [US6] Add the delivery endpoints `{base}/apps/{id}/deliveries`, `/deliveries/{uuid}` and `/redeliver` in `routers/api/v1/app/delivery.go`, hiding payloads of repositories no longer covered (depends on T085)
- [X] T089 [US6] Add webhook address, active state and event selection, with a warning for events lacking their permission, and **Recent deliveries** with redelivery, in `routers/web/app/settings.go`, `templates/app/edit.tmpl` and `templates/app/deliveries.tmpl` (FR-047; depends on T085)

**Checkpoint**: Quickstart scenario 5 passes

---

## Phase 9: User Story 7 - Act on behalf of a signed-in user (Priority: P2)

**Goal**: With consent, an app acts for a user, never beyond that user or the installation.

**Independent Test**: Authorize as a user with write on one covered repository and read on another; writes succeed only on the first.

### Tests for User Story 7

- [X] T090 [P] [US7] Integration test `TestAppActingForUser` following quickstart scenario 6 in `tests/integration/app_user_token_test.go`: consent, lower-of-two access, uncovered repository, suspension of one account only, revocation, user deactivation, site administrator without administrator powers, limited `/user` and `userinfo`, branch protection, badge not settable by the client, and two sessions with refresh reuse

### Implementation for User Story 7

- [X] T091 [P] [US7] Create the `UserSession` model with a conditional counter update in `models/app/session.go`, with constraints per data-model.md `app_user_session.grant_id`, `app_user_session.refresh_counter` and `app_user_session.expires_unix`. A session without its grant is unusable; its row is removed by T104
- [X] T092 [US7] Issue and refresh app tokens in `services/oauth2_provider/access_token.go` and `services/oauth2_provider/token.go`: session ID in the JWT, app lifetimes, only `openid` and `profile` honored, refresh valid 30 days and single-use, reuse revoking the grant. Ordinary OAuth2 applications keep their behavior (R10, FR-041; depends on T091)
- [X] T093 [US7] Apply effective access for user-to-server tokens in `models/perm/access/repo_permission.go`, `DoerTokenAllowsRepo` and `DoerTokenRepoCond` in `models/repo/repo_list.go`: the lower mode per unit, base capped at `read`, no team or collaborator data, and active user, two-factor enforcement and grant checks. Extend `models/perm/access/app_permission_test.go` (FR-038, FR-040; depends on T091)
- [X] T094 [US7] Set the `app-user` credential for these tokens and clear `IsAdmin` in `services/auth/oauth2.go` and `services/auth/basic.go` (FR-039; depends on T092, T093)
- [X] T095 [US7] Show the app and that it acts on the user's behalf on the consent page, limit `userinfo`, and report tokens of unusable apps as inactive, in `routers/web/auth/oauth2_provider.go` and `templates/user/auth/grant.tmpl` (FR-037; depends on T092)
- [X] T096 [US7] Apply the user token rules to the policy, for *pulls*, *statuses* and organization members, in `routers/api/v1/app_policy.go` and `routers/api/v1/org/member.go`, and to packages in `services/context/package.go` (depends on T094)
- [X] T097 [US7] Return only basic identity from `GET /user` for app tokens in `routers/api/v1/user/user.go`, and add `/user/installations` and `/user/installations/{id}/repositories` in `routers/api/v1/app/user.go` (depends on T096)
- [X] T098 [US7] List and revoke app authorizations, naming the app, in `routers/web/user/setting/applications.go` and `templates/user/settings/grants_oauth2.tmpl` (FR-042; depends on T092)
- [X] T099 [US7] Set `via_app_id` from the doer when issues, comments, reviews and releases are created in `models/issues/issue_update.go`, `models/issues/comment.go`, `models/issues/review.go` and `services/release/release.go` (R15, FR-043; depends on T094)
- [X] T100 [P] [US7] Create the `Commit` model in `models/app/commit.go`, with constraints per data-model.md `app_commit.repo_id` and `app_commit.commit_sha`, and record commits made through the API in `services/repository/files/update.go`, `services/repository/files/patch.go` and `services/repository/files/cherry_pick.go` (depends on T094)
- [X] T101 [US7] Add read-only `performed_via_app` to issues, pull requests, comments, reviews, releases and commits in `modules/structs` and `services/convert/issue.go`, `services/convert/pull.go`, `services/convert/issue_comment.go`, `services/convert/pull_review.go`, `services/convert/release.go` and `services/convert/git_commit.go`, loading apps in batches for lists (depends on T099, T100)
- [X] T102 [US7] Show the "via <app>" badge from `templates/shared/user/via_app.tmpl` in `templates/repo/issue/view_content.tmpl`, `templates/repo/issue/view_content/comments.tmpl`, `templates/repo/release/list.tmpl`, `templates/repo/commits_list.tmpl` and `templates/repo/commit_page.tmpl`, without a link for deleted apps (depends on T099, T100)
- [X] T103 [US7] Test in `services/audit/audit_test.go` that events record app and installation for installation tokens, and user and app for user tokens, and fix `services/audit/actor.go` if they do not (FR-067; depends on T094)
- [X] T104 [US7] Remove expired sessions and sessions whose grant is gone in `services/app/cleanup.go` (depends on T065, T091)

**Checkpoint**: Quickstart scenario 6 passes

---

## Phase 10: User Story 8 - One-click setup from a manifest (Priority: P2)

**Goal**: Another site proposes an app; one confirmation creates it and a code returns its credentials.

**Independent Test**: Submit a manifest from another site, confirm, exchange the code, and authenticate with the result.

### Tests for User Story 8

- [X] T105 [P] [US8] Unit test for logo fetching against a local server in `services/app/logo_test.go`: allowed and denied addresses, denied redirect without a request to its target, sixth redirect, size, timeout, bad image, and messages without response content (FR-055 to FR-057)
- [X] T106 [P] [US8] Integration test `TestAppManifest` following quickstart scenario 7 in `tests/integration/app_manifest_test.go`: nothing created before confirmation, cross-site confirmation refused, sign-in midway, another user refused, invalid fields shown as text, expired, used and concurrently exchanged codes, and the hourly limit

### Implementation for User Story 8

- [X] T107 [P] [US8] Create the `Manifest` model with conditional state changes in `models/app/manifest.go`, with constraints per data-model.md `app_manifest.lookup_hash`, `app_manifest.target_owner`, `app_manifest.content`, `app_manifest.user_id`, `app_manifest.claimed_unix`, `app_manifest.code_hash`, `app_manifest.code_used_unix` and `app_manifest.expires_unix`
- [X] T108 [US8] Add a function that always produces a 256×256 PNG in `modules/avatar/avatar.go`, with a test in `modules/avatar/avatar_test.go`
- [X] T109 [US8] Implement logo download, preview storage and use as the bot's avatar in `services/app/logo.go`, following R14: outgoing-request policy on every hop, no credentials, and one download at a time per user (depends on T108)
- [X] T110 [US8] Implement parsing with problems per field, storing, claiming, limits, confirmation and code exchange in `services/app/manifest.go`, with a parsing test in `services/app/manifest_test.go`. Generate the key and client secret only at exchange (R13, FR-050 to FR-054, FR-058; depends on T107, T109)
- [X] T111 [US8] Add the submission, confirmation and creation pages in `routers/web/app/manifest.go` and `templates/app/manifest.tmpl`, reusing `templates/app/permission_review.tmpl`. Only the submission is exempt from cross-origin protection and sign-in (depends on T110)
- [X] T112 [US8] Add the anonymous `POST /app-manifests/{code}/conversions` in `routers/api/v1/app/manifest.go` (depends on T110)
- [X] T113 [US8] Accept `logo_url` in app settings in `routers/api/v1/app/owner.go`, `routers/web/app/settings.go` and `templates/app/edit.tmpl` (depends on T109)
- [X] T114 [US8] Remove expired manifests and unused logo previews in `services/app/cleanup.go` (FR-058; depends on T065, T110)

**Checkpoint**: Quickstart scenario 7 passes

---

## Phase 11: User Story 9 - Discover, request and oversee apps (Priority: P3)

**Goal**: A directory for members, a tab and requests for repository admins, and oversight for site administrators.

**Independent Test**: As a repository admin request an app; as an owner open the notification and install it.

### Tests for User Story 9

- [X] T115 [P] [US9] Integration test `TestAppDiscovery` following the requests and oversight parts of quickstart scenario 8 in `tests/integration/app_discovery_test.go`: directory contents, one notification per open request, no owner controls on the repository tab, and the admin list

### Implementation for User Story 9

- [X] T116 [US9] Create the `Request` model with constraints per data-model.md `app_request.app_id` and `app_request.account_id` in `models/app/request.go`, and request, dismiss and owner notification in `services/app/request.go`; remove requests when the app is installed or deleted, in `services/app/installation.go` and `services/app/app.go` (FR-063)
- [X] T117 [US9] Add `POST /repos/{owner}/{repo}/app-requests` in `routers/api/v1/app/repo.go`, `{base}/app-requests` in `routers/api/v1/app/installation.go`, and `GET /admin/apps` in `routers/api/v1/admin/app.go` (depends on T116)
- [X] T118 [US9] Add the pages of `contracts/web-ui.md`: directory in `routers/web/explore/app.go` and `templates/explore/apps.tmpl`; repository **Apps** tab with **Request an app** in `routers/web/repo/setting/app.go` and `templates/repo/settings/apps.tmpl`; open requests in `templates/app/installation_list.tmpl`; **Site administration → Apps** in `routers/web/admin/app.go` and `templates/admin/apps.tmpl`; and their navigation entries (FR-062; depends on T116)

**Checkpoint**: The requests and oversight parts of quickstart scenario 8 pass

---

## Phase 12: User Story 10 - Let bots work with protected branches (Priority: P3)

**Goal**: Bots of covering apps can be allowlisted, without gaining permissions; their approvals do not count.

**Independent Test**: Allowlist one installed app's bot and confirm it can push while another app's bot cannot.

### Tests for User Story 10

- [X] T119 [P] [US10] Integration test `TestAppBranchProtection` in `tests/integration/app_branch_protection_test.go`: only bots of covering apps can be listed; a listed bot without *contents: write* or the repository cannot push or merge by Git or API; a bot's status can be required; its approval does not count, with and without a rule; uninstall clears the lists

### Implementation for User Story 10

- [X] T120 [US10] Keep and offer bots of installations covering the repository for the push, force-push, deletion, merge and bypass lists, but not for approvals, in `updateUserWhitelist` in `models/git/protected_branch.go`, `routers/web/repo/setting/protected_branch.go` and `routers/api/v1/repo/branch.go` (R17, FR-059)
- [X] T121 [P] [US10] Return `false` for app bots in `IsOfficialReviewer` in `models/issues/review.go`, with a case in `models/issues/review_test.go` (FR-060)

**Checkpoint**: The protected-branch part of quickstart scenario 8 passes

---

## Phase 13: Polish & Cross-Cutting Concerns

**Purpose**: Metrics, documentation, full validation, and release

- [X] T122 [P] Add the gauges in `modules/metrics/collector.go` and `models/activities/statistic.go`, and the counters in `modules/metrics/app.go`, incremented in `services/app/token.go` and `services/webhook/deliver.go` and not for dropped events (R19, FR-068)
- [X] T123 [P] Add e2e tests for install, approve and suspend, and for manifest confirmation, in `tests/e2e/apps.test.ts`
- [X] T124 [P] Test in `tests/integration/app_disabled_test.go` that turning the feature off refuses app credentials, hides endpoints, sends no events and keeps data
- [X] T125 [P] Prepare the companion documentation outside this repository: configuration cheat sheet; developer guide with the `installation_id` warning (FR-020); owner and administrator guides covering package limits (R6), internal logo servers (R14) and organization ownership of production apps. List the pull requests in `specs/001-gitea-apps/quickstart.md` **Note**: drafts are in quickstart.md, the pull requests are not opened yet
- [X] T126 Try one Go and one JavaScript GitHub App client library against the API, and correct incompatible fields in `modules/structs/app.go` or record them in `specs/001-gitea-apps/contracts/rest-api.md`
- [X] T127 Run all of `specs/001-gitea-apps/quickstart.md`, including the integration and migration tests on MySQL, PostgreSQL and MSSQL, and check that logs contain no secret, key or token
- [X] T128 After T122 to T127 pass, set `ENABLED = true` as the default in `modules/setting/app.go` and `custom/conf/app.example.ini`

---

## Dependencies & Execution Order

### Phase dependencies

```text
Setup → Foundational → US1 → US2 ─┬→ US3 → US4 ─┬→ US7
                         │        │             ├→ US9 (also needs US5 for notifications)
                         │        │             └→ US10
                         │        ├→ US5
                         │        └→ US6 (hooks into US4 and US5)
                         └→ US8 (also needs US2 for the review template, US3 for cleanup)
All stories → Polish
```

- The stories build on one another, because nothing can be installed before it is registered, or issue tokens before it is installed. Each still has its own test and is useful when delivered in this order.
- **US3 and US4** are released together: tokens must not be issued without a way to stop them.
- **US5** needs only US2 to build, but its test uses tokens from US3.
- **US6** can start after US2. T086 needs the suspension (T067) and approval (T074) services.
- **US8** depends on US1, T043 and, for cleanup, T065.
- **T128** turns the feature on and must be last.

### Within each story

Tests first, then models, services, endpoints and pages. Dependencies inside a phase are stated on each task.

### Parallel opportunities

- **Setup**: T003 and T004.
- **Foundational**: T005, T006, T012 and T014 together; T010 and T011 after T009.
- **After US2**: US3, US5 (up to its test) and US6 (except T086) by different people.
- **After US4**: US7, US8, US9 and US10, provided US5 is finished before US9.
- **Shared files**: the locale file and the two route files conflict between stories; merge often.

---

## Parallel Examples

```text
US1: T017 assertion test | T018 integration test | T019 App model | T020 Key model
US2: T033 integration test | T034 installation model
US3: after T047: T057 refs/for | T059 auto-merge | T060 registry JWT
US4: T066 test, while T067 is implemented
US5: T072 test | T073 permission changes | T075 notifications
US6: T081 test | T082 dispatch rules
US7: T090 test | T091 sessions; later T100 commits beside T099
US8: T105 logo test | T106 manifest test | T107 manifest model
US9: T115 test, while T116 is implemented
US10: T119 test | T120 allowlists | T121 reviewer check
Polish: T122 metrics | T123 e2e | T124 disabled feature | T125 documentation
```

---

## Implementation Strategy

### MVP

1. Finish Setup, Foundational and US1, and validate scenario 1. This is the smallest testable increment: an app exists and can identify itself.
2. The first version useful to design partners is **US1 to US4**: register, install, work and stop. US5 follows before any wider use, because until then an app's access cannot grow.

### Incremental delivery

Follow the [delivery steps](plan.md#delivery): each phase is one or more focused pull requests, with the feature off by default until T128. Stop at each checkpoint and run its quickstart scenario.

---

## Notes

Decisions made while generating these tasks, since nobody was available to ask:

- **Uninstall** is built in US2, as in the plan; US4 adds ending tokens and clearing allowlists.
- **Instance-wide suspension** has only API endpoints in US4; its page comes with the admin list in US9.
- **Event rules** live in `models/app/event.go` and `models/app/dispatch.go`, not in `services/app` as the plan outlines, to avoid an import cycle with `services/webhook`.
- **The badge** is for user-to-server tokens only (FR-043). Content by a bot already names the app.
- **The slug** is derived from the name at creation and never changes, because bots cannot be renamed.
- **SC-011** is measured with design partners and has no task.
