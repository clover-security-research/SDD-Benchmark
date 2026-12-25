---

description: "Task list for Gitea Apps"
---

# Tasks: Gitea Apps

**Input**: Design documents from `/specs/001-gitea-apps/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included, because SC-005, the [route test obligation](./contracts/permissions.md#test-obligation) and the plan's [test strategy](./plan.md#test-strategy) ask for them. They are kept to the fewest that cover the behaviour, as `AGENTS.md` requires.

**Organization**: One phase per user story. Stories of equal priority follow the plan's implementation order, so Story 7 comes before Stories 5 and 6.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: The user story in spec.md the task belongs to
- *DM* followed by `table.column` cites the canonical definition of that field in [data-model.md](./data-model.md). *R1*–*R21* are decisions in [research.md](./research.md)

## Conventions for every task

- Read the `docs/` guides for the area first, and follow `AGENTS.md`: 2026 copyright header in new `.go` files, `make fmt`, lint what changed, almost no comments.
- Dependencies flow `cmd → routers → services → models → modules`. `models/user` and `models/repo` must not import `models/app`; conditions there name the tables in SQL.
- User-visible text goes only into `options/locale/locale_en-US.json`, added by the task that uses it. Tasks marked [P] may both touch this file, `routers/web/web.go` or `routers/api/v1/api.go` for their own lines; merge those edits one after the other.
- New API request structs are registered in `routers/api/v1/swagger/options.go`, responses in `routers/api/v1/swagger/app.go`; run `make generate-swagger`.
- No secret, token, assertion, code or hash of one may reach a log line, error or audit entry (FR-055).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration that everything else reads

- [X] T001 Create `modules/setting/apps.go` with the `[apps]` keys, defaults, caps and startup warnings of [contracts/configuration.md](./contracts/configuration.md), load it from `modules/setting/setting.go`, and cover caps and invalid values in `modules/setting/apps_test.go`. Until T074, `ENABLED` defaults to `false` (FR-054)
- [X] T002 [P] Document the `[apps]` section and `[cron.cleanup_apps]` in `custom/conf/app.example.ini`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, bot accounts, the acting-user data and a permission model that refuses by default

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema and models

- [X] T003 Create migration 370 in `modelmigration/v29/v370.go` and register it in `modelmigration/migrations.go` (next free number if taken). It creates all tables under *New tables* and adds all columns under *Changed tables* in data-model.md, using `SyncWithOptions(IgnoreDrop...)`. Verify embedded permission columns get the documented names on all four databases
- [X] T004 Add `modelmigration/v29/v370_test.go`: existing `webhook`, `hook_task`, `notification`, `issue`, `comment` and `release` rows survive with the new columns at their defaults
- [X] T005 [P] Create `models/app/permission.go`: the embedded permission struct, API names, `min`, "at most" comparison, difference between two sets, and parsing that refuses unknown categories or levels. Fields per DM `perm_contents`, `perm_issues`, `perm_pull_requests`, `perm_statuses`, `perm_releases`, `perm_packages`, `perm_members` (Shared value types → Permissions) (FR-003)
- [X] T006 [P] Create `models/app/event.go`: bit mask with the fixed positions of data-model.md (Shared value types → Events), names, the category each event needs (FR-046 table), and validation that each requested event has its category at *read* or above
- [X] T007 [P] Add unit tests for T005 and T006 in `models/app/permission_test.go`, including that `check_run` is reported as unsupported rather than unknown
- [X] T008 Create `models/app/app.go` with the App model, lookups by ID, slug and bot user, list by owner and public directory query ordered by `id`. Fields per DM `app.owner_id`, `app.bot_user_id`, `app.oauth2_application_id`, `app.slug`, `app.name`, `app.description`, `app.homepage_url`, `app.is_public`, `app.events`, `app.permissions_version`, `app.is_suspended`, `app.suspended_unix` and the embedded permissions (*requested*)
- [X] T009 Create `models/app/installation.go` with the installation and its selected repositories: *active*, *pending change* and *covers* as defined in data-model.md, always joining on the repository's current owner. Fields per DM `app_installation.app_id`, `app_installation.owner_id`, `app_installation.all_repositories`, `app_installation.events`, `app_installation.reviewed_version`, `app_installation.reviewed`, `app_installation.installer_id`, `app_installation.is_suspended`, `app_installation.suspended_unix`, `app_installation.suspended_by_id`, the embedded permissions (*approved*), and DM `app_installation_repo.installation_id`, `app_installation_repo.repo_id`
- [X] T010 Create `models/app/token.go` with the installation token and its repository list: create, look up by hash, revoke, delete ended ones. Fields per DM `app_installation_token.installation_id`, `app_installation_token.token_hash`, `app_installation_token.is_repo_limited`, `app_installation_token.created_unix`, `app_installation_token.expires_unix`, `app_installation_token.revoked_unix`, the embedded permissions (*granted at issue*), and DM `app_installation_token_repo.token_id`, `app_installation_token_repo.repo_id`
- [X] T011 [P] Add the new columns to the existing structs, matching the migration: `models/webhook/webhook.go` (DM `webhook.app_id`, `webhook.secret_encrypted`), `models/webhook/hooktask.go` (DM `hook_task.installation_id`, `hook_task.repo_id`, `hook_task.app_category`), `models/activities/notification.go` (DM `notification.app_installation_id`, `notification.app_request_id`), and `via_app_id` in `models/issues/issue.go`, `models/issues/comment.go`, `models/repo/release.go` (DM `issue.via_app_id`, `comment.via_app_id`, `release.via_app_id`)
- [X] T012 Require `app_id = 0` in every system, default, repository and owner webhook query in `models/webhook/webhook_system.go` and `models/webhook/webhook.go`, and extend `models/webhook/webhook_system_test.go`: an app webhook is neither listed as a default webhook nor copied by `CopyDefaultWebhooksToRepo` (R12)
- [X] T013 [P] Add minimal `models/fixtures/app.yml`, `app_installation.yml`, `app_installation_repo.yml`, `app_installation_token.yml` and `app_installation_token_repo.yml`, with the bot in `models/fixtures/user.yml`; cover one *All* and one *Selected* installation. Check that tests counting users still pass

### Bot accounts

- [X] T014 [P] Create `models/user/app_bot.go`: slug validation, `User.IsAppBot()`, and the only function that inserts a `<slug>[bot]` user, refusing built-in account names and existing names, including bots of deleted apps (R9, FR-004). Verify that `releasedesk[bot]@<NO_REPLY_ADDRESS>` is accepted by Git and resolves back to the bot; record the result in `models/user/app_bot_test.go`
- [X] T015 Refuse app bots wherever a credential, role or changed nature could be given (FR-005): `services/user/update.go` (`UpdateUser`, `UpdateAuth`, `CheckConvertUserType`), `services/user/email.go`, `services/user/user.go` (`RenameUser`, `DeleteUser`, `DeleteInactiveUsers`), `models/auth/access_token.go`, `models/auth/oauth2.go` (except the app's own client), `models/auth/twofactor.go`, `models/auth/webauthn.go`, `models/asymkey/ssh_key.go`, `models/asymkey/gpg_key_add.go`, `services/asymkey/ssh_key_principals.go`, `services/org/team.go`, `models/organization/org.go` (`AddOrgUser`), `services/repository/collaboration.go`; return `403`/`422` instead of `500` in `routers/api/v1/admin/` and `routers/web/admin/users.go`
- [X] T016 Add a table-driven test in `services/user/app_bot_test.go` that tries each path of T015 and checks that `CountUsers` does not count the bot (SC-011)

### Acting user and permissions

- [X] T017 Add the `app-installation` and `app-user` kinds to `models/user/user_extdata.go`, holding identifiers and credential expiry only, and make `GetDoerPermissionUser` in `models/user/user_system.go` dispatch on the prefix, fail on an unknown one and clear `IsAdmin` for `app-user` (R1). `GetDoerCredential` returns installation and token ID, or app and grant ID. Test round trips and unknown prefixes in `models/user/user_extdata_test.go`; Actions, deploy key and access token data stay unchanged
- [X] T018 Create `models/app/grant.go`: from the doer data, load what is currently allowed for a repository or an account, checking feature flag, app and installation suspension, token or OAuth2 grant present and unexpired, coverage, and the lower of issued and approved permissions. At most three indexed queries per repository (depends on T008–T010, T017; FR-019, FR-025)
- [X] T019 Compute app permissions at the start of `GetDoerRepoPermission` and `GetIndividualUserRepoPermission` in `models/perm/access/repo_permission.go` as in R2: explicit mode for every unit, never *admin* or *owner*, no access when anything is missing even on public repositories, lower-of per unit for user tokens from a freshly loaded user, no access for a bot without app data. Carry commit statuses beside the units
- [X] T020 Add the unit table (credential × installation state × category) to `models/perm/access/app_permission_test.go`, including site administrator, organization owner, public repository not covered, and transferred repository. Existing tests in `models/perm/access/` must pass unchanged
- [X] T021 Extend `DoerTokenRepoCond` and `DoerTokenAllowsRepo` in `models/repo/repo_list.go` with `EXISTS` conditions on the installation tables, and apply them in `SearchRepositoryCondition` and `AccessibleRepositoryCondition` (R4, FR-020). Add list and count cases to `models/repo/repo_list_test.go`
- [X] T022 Create `routers/common/app_access.go` with the `appAccess(category)` pre-middleware, with explicit level and either/both variants, and the gate that answers `403` to an app token on an unmarked route (R3, FR-021). The gate must not rely on `tokenRequiresScopes`, which lets a doer without scopes through
- [X] T023 Install the gate directly after `apiAuth` in `routers/api/v1/api.go`, refuse `sudo` to app tokens, check the granted category in `repoAssignment()`, `orgAssignment()` and the package assignment, and mark each route listed in [contracts/permissions.md](./contracts/permissions.md) individually, never by group. Return the statuses of its *Refusals* table
- [X] T024 Add `routers/api/v1/app_routes_test.go`: walk all registered routes and fail if marked routes and the expected list differ in either direction
- [X] T025 Refuse app tokens on all web routes with `AllowBasic` or `AllowOAuth2` except Git HTTP, LFS and OAuth2 userinfo, in `newWebAuthMiddleware` in `routers/web/web.go` (R3)
- [X] T026 [P] Register the identifiers of [contracts/audit-events.md](./contracts/audit-events.md) in `models/audit/action.go`, with their messages, and make the credential of app doers readable in `services/audit/event.go`

**Checkpoint**: Migration and guard tests pass, and nothing can be reached with an app credential yet

---

## Phase 3: User Story 1 - Register an app and install it on chosen repositories (Priority: P1) 🎯 MVP

**Goal**: A developer registers an app and gets a key; an account owner reviews it and installs it on chosen repositories.

**Independent Test**: Register an app, generate a key, install it on an organization with two of three repositories selected, and confirm the installation page shows the reviewed permissions and exactly those two repositories.

### Tests for User Story 1

> Write these first and see them fail

- [X] T027 [P] [US1] Add `services/app/app_test.go`: limit per owner under concurrent creation, disallowed user apps, slug collision, third key refused, private app not installable elsewhere, second installation refused, repository of another account refused
- [X] T028 [P] [US1] Add `tests/integration/app_install_test.go`: register by form and API, generate a key, install as owner with two repositories, redirect with `installation_id`, refusal for a plain member (`TestAppInstall…`)
- [X] T029 [P] [US1] Add `tests/e2e/apps.test.ts`: the install button stays disabled until a choice is made, then install with a selection using the keyboard

### Implementation for User Story 1

- [X] T030 [P] [US1] Create `models/app/key.go`: fields per DM `app_key.app_id`, `app_key.fingerprint`, `app_key.public_key`, `app_key.created_unix`, `app_key.last_used_unix`; look up by fingerprint **and** app ID
- [X] T031 [US1] Create `services/app/app.go`: in one transaction under a per-owner `globallock`, create bot, confidential OAuth2 client owned by the bot, webhook row and app; update everything except the slug; record `app:create` and `app:update` with changed field names (FR-001, FR-002, FR-006, FR-029). Validation per DM `app.slug`, `app.name`, `app.description`, `app.homepage_url`, `app.events`; the webhook secret is stored only in DM `webhook.secret_encrypted`. Changing permissions or events of an app with installations is refused until T091
- [X] T032 [US1] Create `services/app/key.go`: generate RSA 2048 in PKCS#1 PEM under a per-app `globallock`, return the private key once, delete keys, audit both (FR-008, R15)
- [X] T033 [P] [US1] Create `services/app/logo.go` for uploaded logos: existing avatar checks and `LOGO_MAX_SIZE`, then always re-encode to 256×256 and store as the bot's avatar. `avatar.ProcessAvatarImage` returns small files unchanged, so add a re-encoding variant in `modules/avatar/avatar.go` (FR-041)
- [X] T034 [US1] Create `services/app/install.go`: install with the reviewed `permissions_version`, change the repository selection, visibility rule for private apps, audit entries. Saves nothing if the version changed; enforces DM `app_installation.app_id` with `app_installation.owner_id` and the owner rule of DM `app_installation_repo.repo_id` (FR-012, FR-013, FR-015)
- [X] T035 [P] [US1] Create `modules/structs/app.go` with the App, key and Installation objects and options of [contracts/rest-api.md](./contracts/rest-api.md), and register them in `routers/api/v1/swagger/app.go` (exists already) and `routers/api/v1/swagger/options.go`
- [X] T036 [US1] Create `services/convert/app.go`: owner-only fields, categories at *none* omitted, owners the viewer may not see hidden (FR-007)
- [X] T037 [US1] Implement list, create, get, edit and key endpoints in `routers/api/v1/app/manage.go` for `/user/apps` and `/orgs/{org}/apps`, with token scopes and status codes of the contract; routes in `routers/api/v1/api.go` stay unmarked for app tokens (FR-057, FR-058). `DELETE` of an app follows in T070
- [X] T038 [US1] Implement list, get, repositories and `PUT` of the selection in `routers/api/v1/app/installation_manage.go` for `/orgs/{org}/installations`. An empty `repository_ids` is allowed here and means nothing is covered
- [X] T039 [P] [US1] Create `services/app/describe.go` with the plain-language sentence for each permission and event, stating that *contents: write* includes workflow files, and its texts in `options/locale/locale_en-US.json`
- [X] T040 [US1] Add form structs in `services/forms/app_form.go` and shared handlers in `routers/web/shared/app/app.go` for the app list, **New app**, *General*, *Permissions & events* and *Keys* tabs, client secret regeneration, and one-time display with `Cache-Control: no-store`
- [X] T041 [US1] Add shared handlers in `routers/web/shared/app/installation.go` for the list of installations and the installation page: permissions, events and repository selection
- [X] T042 [US1] Connect both to users and organizations in `routers/web/user/setting/apps.go`, `routers/web/org/setting/apps.go` and `routers/web/web.go`; `404` when the feature is off
- [X] T043 [US1] Create `routers/web/app/app.go` with the directory, app page and install page at `/-/apps…` as in [contracts/web-ui.md](./contracts/web-ui.md); after installing, redirect to the first callback URL with `installation_id`, or to the installation page; an existing installation is linked instead of installed twice (FR-007, FR-012–014)
- [X] T044 [P] [US1] Create the settings templates in `templates/shared/app/` (list, edit tabs, keys, installations, installation, permission list) and `templates/{user,org}/settings/apps.tmpl` and `installations.tmpl`, with links in both `navbar.tmpl` files
- [X] T045 [P] [US1] Create `templates/app/directory.tmpl`, `templates/app/view.tmpl` and `templates/app/install.tmpl`; names and descriptions are plain text
- [X] T046 [US1] Create `web_src/js/features/apps.ts` for the repository choice and search on install and installation pages, and initialize it in `web_src/js/index.ts` (depends on T045)

**Checkpoint**: Quickstart scenario 1 passes. The app cannot do anything yet

---

## Phase 4: User Story 2 - An app works as itself with short-lived credentials (Priority: P1)

**Goal**: The app proves its identity, obtains a token of at most one hour and uses it on API, Git, LFS and packages as its bot.

**Independent Test**: With an app installed on one of two private repositories with *contents: read*, obtain a token, read the covered repository, and confirm that writing to it and reading the other are refused on every surface.

### Tests for User Story 2

> Write these first and see them fail

- [X] T047 [P] [US2] Add `services/auth/app_assertion_test.go`: each required claim missing or out of range, skew at the limits, other algorithms, key of another app, deleted key, both keys during rotation, suspended app
- [X] T048 [P] [US2] Add `tests/integration/app_scope_test.go`: one table of out-of-scope requests run over API, Git, LFS and packages, written so that Story 5 can add the user token as a second credential. Includes private repository not revealed, lists with `X-Total-Count`, narrowed token, `sudo`, account and admin routes, and token refused after revocation and expiry (SC-005)
- [X] T049 [P] [US2] Add `tests/integration/app_package_test.go`: a *Selected* installation reaches only linked packages, cannot create unlinked ones or read shared indexes, and an upload with it leaves other packages in the shared index

### Implementation for User Story 2

- [X] T050 [P] [US2] Create `services/auth/app_assertion.go`, used only on `/api/v1/app…`: lookup by `kid` and `iss` together, RS256 only, claim limits of [contracts/app-authentication.md](./contracts/app-authentication.md), one error message, last use updated at most once a minute (DM `app_key.last_used_unix`) (FR-009–011)
- [X] T051 [US2] Create `services/app/token.go`: issue with optional narrowing, refuse anything beyond what is requested and approved, revoke, audit with repository count and permissions. Prefix `gai_`, 32 random bytes; lifetime per DM `app_installation_token.expires_unix`, hash per DM `app_installation_token.token_hash` (FR-017, FR-018)
- [X] T052 [US2] Implement `GET /app`, `GET /app/installations[/{id}]` and `POST /app/installations/{id}/access_tokens` in `routers/api/v1/app/app.go`, in a route group of `routers/api/v1/api.go` outside the shared authentication so that sessions and other credentials are refused. Empty lists give `422`; the message for an uncovered repository does not reveal whether it exists. Check GitHub's current field names and status codes against its documentation
- [X] T053 [US2] Create `services/auth/app_token.go` and call it from `services/auth/oauth2.go` (header only, not query parameters) and `services/auth/basic.go` (token as password, any username) to set the bot with `app-installation` data; suspended, revoked or expired gives `401` without falling through to other methods
- [X] T054 [US2] Implement `GET /installation/repositories` and `DELETE /installation/token` in `routers/api/v1/app/installation.go` (FR-023)
- [X] T055 [US2] Git over HTTP in `routers/web/repo/githttp.go`: check app tokens before anonymous access to public repositories, refuse push-to-create and wikis; carry the doer data through `routers/private/internal_repo.go` and `routers/private/hook_pre_receive.go`, and require *pull requests: write* for `refs/for/*` in `services/agit/agit.go`
- [X] T056 [US2] LFS in `services/lfs/server.go`: accept app tokens, and re-check doer data and permission each time an LFS token is used. Extend `services/lfs/server_test.go`
- [X] T057 [US2] Queue the doer data in `modules/repository/push.go` and `routers/private/hook_post_receive.go`, and rebuild the limited doer in `services/repository/push.go`, so that closing issues from commit messages uses only the app's permissions (R5)
- [X] T058 [P] [US2] Close the remaining paths of R5 in the API: `routers/api/v1/repo/pull.go` (no `merge_when_checks_succeed`; merge and update also need *contents: write*; branch deletion checks the head repository; the head repository must be covered), `routers/api/v1/repo/release.go`, `release_tags.go` and `services/release/release.go` (tags need *contents: write*), `services/convert/repository.go` (parent omitted unless covered), `routers/api/v1/repo/branch.go` (`merge-upstream`)
- [X] T059 [P] [US2] Limit mixed lists and cross-repository references to granted categories and coverage: `routers/api/v1/repo/issue.go`, `issue_comment.go`, `issue_dependency.go` and `services/convert/issue_comment.go`
- [X] T060 [P] [US2] Commit statuses with only *commit statuses: write*, usable as required checks, in `routers/api/v1/repo/status.go` and `services/repository/commitstatus/commitstatus.go` (FR-052)
- [X] T061 [P] [US2] Make `IsUserOfficialReviewer` in `models/git/protected_branch.go` false for app bots and leave them out of `services/pull/reviewer.go`; test in `models/git/protected_branch_test.go` (FR-051)
- [X] T062 [US2] Packages, access: limit the mode to the installation's *packages* permission and put the repository filter on the context in `services/context/package.go`; carry doer data and a no-later expiry in `services/packages/auth.go` and `routers/api/packages/auth.go` (R11)
- [X] T063 [US2] Packages, filter: apply it in `models/packages/package.go`, `package_version.go`, `package_file.go` and `descriptor.go`, after checking that **every** query in the subpackages `alpine`, `arch`, `conan`, `conda`, `container`, `cran`, `debian`, `nuget` and `rpm` passes through it, and fix those that do not. `TryInsertPackage` looks without the filter and refuses an existing uncovered package (depends on T062; FR-022)
- [X] T064 [US2] Packages, registries: drop the filter when building shared indexes in `services/packages/{alpine,arch,debian,rpm,cargo}/`, resolve the repository link before creation in `routers/api/packages/npm/npm.go`, and refuse creating unlinked packages in `services/packages/packages.go` (depends on T063)
- [X] T065 [US2] Create `services/app/cleanup.go` and register `cleanup_apps` in `services/cron/tasks_basic.go`, deleting tokens that ended over an hour ago as in [contracts/configuration.md](./contracts/configuration.md#cron)

**Checkpoint**: Quickstart scenario 2 passes and T048 is green for installation tokens. Stories 1 and 2 are the smallest useful product, but must not be enabled without Story 3

---

## Phase 5: User Story 3 - Stop a misbehaving app at once (Priority: P1)

**Goal**: An owner, or the site administrator for the whole instance, cuts off an app from the next request.

**Independent Test**: Issue an installation token, suspend the installation, and confirm the next request is refused for that account while another installation of the same app keeps working. The user token half is covered by T020 now and end to end by T104.

### Tests for User Story 3

> Write these first and see them fail

- [X] T066 [P] [US3] Add `tests/integration/app_suspend_test.go`: with a token issued beforehand, next-request refusal on API, Git, LFS (including an LFS token already issued) and packages after suspend, uninstall, deselecting a repository, instance-wide suspension and `ENABLED = false`; selection and permissions unchanged after unsuspending; owners cannot lift an instance-wide suspension (SC-003)
- [X] T067 [P] [US3] Add `services/app/lifecycle_test.go`: transfer and deletion of a repository, account with installations deleted, account owning apps refused, app deleted with its slug still reserved, and an emptied selection that covers nothing

### Implementation for User Story 3

- [X] T068 [US3] Create `services/app/suspend.go`: suspend and unsuspend an installation (DM `app_installation.is_suspended`, `app_installation.suspended_unix`, `app_installation.suspended_by_id`) and an app instance-wide (DM `app.is_suspended`, `app.suspended_unix`), with audit entries (FR-032, FR-034)
- [X] T069 [US3] Create `services/app/uninstall.go`: delete the installation with selection, tokens and lists, and remove the bot from the account's branch protection. Extend `RemoveUserIDFromProtectedBranch` in `models/git/protected_branch.go`, which misses the bypass lists (FR-033)
- [X] T070 [US3] Add app deletion to `services/app/app.go` as in the *Deletion* table of data-model.md: uninstall everywhere, delete keys, client and grants, keep the bot with `ProhibitLogin`, leave the webhook row for the cleanup task. Add `DELETE …/apps/{slug}` in `routers/api/v1/app/manage.go` and the delete form in `routers/web/shared/app/app.go` (depends on T069)
- [X] T071 [US3] Lifecycle (R20): remove selected and token rows in the transactions of `services/repository/transfer.go` and `services/repository/delete.go`; in `services/user/user.go`, `services/user/delete.go` and `services/org/org.go` refuse deleting an account that owns apps, delete them on purge, and uninstall the account's installations; refuse type conversion in `services/user/update.go`
- [X] T072 [US3] Add **Suspend**, **Unsuspend** and **Uninstall** to `routers/web/shared/app/installation.go` and `templates/shared/app/installation.tmpl`, with suspend at the top and at most two actions (SC-004), and `DELETE …/{id}` and `PUT`/`DELETE …/suspended` to `routers/api/v1/app/installation_manage.go`
- [X] T073 [US3] Add a minimal `/-/admin/apps` with suspend and unsuspend in `routers/web/admin/apps.go`, `templates/admin/apps/list.tmpl`, `templates/admin/navbar.tmpl` and `routers/web/web.go`
- [X] T074 [US3] After a separate security review of Phases 2, 4 and 5 has no open finding and T020, T024, T048, T049 and T066 pass on all four databases, set the default of `ENABLED` to `true` in `modules/setting/apps.go`

**Checkpoint**: Quickstart scenario 3 passes except for webhooks. Stories 1–3 form the design-partner beta

---

## Phase 6: User Story 4 - Receive one webhook stream (Priority: P2)

**Goal**: One signed stream with the subscribed events of all installations, with inspection and redelivery.

**Independent Test**: Install an app on one of two repositories, cause a subscribed event in both, and confirm exactly one signed delivery arrives and appears under *Deliveries*.

### Tests for User Story 4

> Write these first and see them fail

- [X] T075 [P] [US4] Add `services/webhook/app_test.go`: eligibility per event and category (*issue comment* on issue and pull request), unselected repository, unapproved event, suspended between queueing and sending, lifecycle notice still sent, deleted repository, refused redelivery, signature with the decrypted secret
- [X] T076 [P] [US4] Add `tests/integration/app_webhook_test.go`: one delivery for a push in the covered repository of two, with the `installation` object, and the lifecycle events of install, selection change, suspend and uninstall

### Implementation for User Story 4

- [X] T077 [US4] Create `services/webhook/app.go` with the eligibility rules of [contracts/webhooks.md](./contracts/webhooks.md#subscribed-events), finding installations with one indexed query per event, and call it from `PrepareWebhooks` in `services/webhook/webhook.go`; store DM `hook_task.installation_id`, `hook_task.repo_id` and `hook_task.app_category`, and add `installation` to the payload when the task is created. Confirm the notifier methods for `repository` and release events provide what the lookup needs (FR-045–047)
- [X] T078 [US4] Re-check eligibility just before sending in `Deliver` in `services/webhook/deliver.go`, marking ineligible tasks as not sent, and in `ReplayHookTask`; sign with DM `webhook.secret_encrypted` (depends on T077; FR-032, FR-049)
- [X] T079 [US4] Add `member`, `installation` and `installation_repositories` to `modules/webhook/type.go` and their payloads to `modules/structs/hook.go`, not offered to repository webhooks
- [X] T080 [US4] Add organization member methods to `services/notify/notifier.go`, `notify.go` and `null.go`; call them where membership actually changes in `services/org/team.go` (`AddTeamMember`) and `services/org/user.go` (`RemoveOrgUser`); deliver `member` without email addresses from `services/webhook/notifier.go`
- [X] T081 [US4] Send the lifecycle events from `services/app/install.go`, `suspend.go`, `uninstall.go` and `app.go`, and from repository transfer and deletion, including one `suspended` per active installation on instance-wide suspension (depends on T079; FR-048)
- [X] T082 [US4] Extend `services/app/cleanup.go`: delete webhook rows of deleted apps once their last notice was attempted
- [X] T083 [US4] Add the *Deliveries* tab with the account concerned and **Redeliver** in `routers/web/shared/app/delivery.go` and `templates/shared/app/deliveries.tmpl`, reusing `templates/repo/settings/webhook/history.tmpl` where possible (FR-006, FR-049)

**Checkpoint**: Quickstart scenario 4 passes, and the webhook parts of scenario 3

---

## Phase 7: User Story 7 - Evolve an app without surprising account owners (Priority: P2)

**Goal**: Additions wait for the owner's approval; reductions apply at once; owners are told.

**Independent Test**: Install an app with *issues: read*, change it to *issues: write*, and confirm new tokens remain read-only until the owner approves.

### Tests for User Story 7

> Write these first and see them fail

- [X] T084 [P] [US7] Add `services/app/approve_test.go`: raise, lower, remove and add again, added event, decline, approval with an outdated version, and approved never above requested when approval and reduction run at the same time (SC-006)
- [X] T085 [P] [US7] Add `tests/integration/app_approve_test.go`: a token issued before a reduction loses it on the next request; owners receive one notification and one email per change
- [X] T086 [P] [US7] Add the approval of a change, with its **Updated** marks, to `tests/e2e/apps.test.ts`

### Implementation for User Story 7

- [X] T087 [US7] Create `services/app/approve.go`: approve or decline against DM `app_installation.reviewed_version` and `app_installation.reviewed`, with a conditional update, audit entry and nothing saved for an outdated version (FR-030)
- [X] T088 [P] [US7] Add the *app* notification source to `models/activities/notification.go` and `notification_list.go` for DM `notification.app_installation_id`, with `repo_id` 0: list and count queries that join the repository must accept these rows, and `GET /notifications` in `routers/api/v1/notify/` omits them (R18)
- [X] T089 [US7] Show app notifications in `routers/web/user/notification.go` and `templates/user/notification/notification_div.tmpl`, linking to the installation page
- [X] T090 [P] [US7] Create `services/mailer/mail_app.go`, `templates/mail/org/app_permissions.tmpl` and its `.devtest.yml`, one mail per recipient language, saying what changed and whether approval is needed
- [X] T091 [US7] Allow permission and event changes of installed apps in `services/app/app.go`: under a per-app `globallock`, increase DM `app.permissions_version` and lower all installations in the same transaction with conditional updates, checking `&` on `events` in bulk updates on MSSQL; then notify owners once per save (depends on T087–T090; FR-029–031)
- [X] T092 [US7] Mark changed lines **Updated** with old and new level, and add **Approve** and **Decline**, in `routers/web/shared/app/installation.go` and `templates/shared/app/installation.tmpl`
- [X] T093 [US7] Make permissions and events editable for installed apps in `templates/shared/app/` and `routers/web/shared/app/app.go`, and add `approve` (`409` if it differs from what is requested now) and `pending` to `routers/api/v1/app/installation_manage.go` and `services/convert/app.go`

**Checkpoint**: Quickstart scenario 7 passes

---

## Phase 8: User Story 5 - Act on behalf of a signed-in user (Priority: P2)

**Goal**: An app acts for a consenting user, never beyond what both the user and the installation may do.

**Independent Test**: With an installation that has *releases: write* on two repositories, sign in as a user who can write to one and only read the other, and confirm a release can be created only in the first.

### Tests for User Story 5

> Write these first and see them fail

- [X] T094 [P] [US5] Add `tests/integration/app_user_token_test.go`: consent required the first time, code exchange, refresh, lifetimes, the release scenario, no email in userinfo, `GET /user` refused, `GET /user/repos` limited to covered repositories, revocation of both tokens, refresh while one installation is suspended
- [X] T095 [P] [US5] Run the table in `tests/integration/app_scope_test.go` with a user token as well, for an ordinary user, an organization owner and a site administrator (SC-005)

### Implementation for User Story 5

- [X] T096 [US5] Issue tokens for app clients in `services/oauth2_provider/access_token.go`: fixed `openid profile`, no email or groups, `USER_TOKEN_LIFETIME`, 30-day refresh token (FR-024, SC-007)
- [X] T097 [US5] Apply the app rules in `routers/web/auth/oauth2_provider.go` to authorize, grant, exchange, refresh, userinfo and introspection: registered callback only, `scope` ignored, first consent not skippable, refused if the app is deleted or suspended or the feature is off, and private apps limited to the users named in R8
- [X] T098 [P] [US5] Show app, owner if visible, and "act on your behalf" on the consent page `templates/user/auth/grant.tmpl`
- [X] T099 [US5] Return a user with `app-user` data for tokens of app clients in `services/auth/oauth2.go`, for Bearer and for Basic in `services/auth/basic.go`; clear `IsAdmin` (FR-025, FR-026)
- [X] T100 [US5] List authorized apps with **Revoke** in `routers/web/user/setting/applications.go` and `templates/user/settings/grants_oauth2.tmpl`; revoking deletes the grant (FR-027). Confirm app clients do not appear in the user, organization or admin OAuth2 application lists
- [X] T101 [P] [US5] Create `models/app/commit.go` with DM `app_commit.repo_id`, `app_commit.commit_sha` and `app_commit.app_user_id`; delete rows in `services/repository/delete.go`
- [X] T102 [US5] Record the app from the doer data in one place per type: DM `issue.via_app_id` in `services/issue/issue.go`, DM `comment.via_app_id` in `models/issues/comment.go`, DM `release.via_app_id` in `services/release/release.go`, and commits made by `services/repository/files/update.go`, `services/repository/files/patch.go` and `services/pull/merge.go` (depends on T101)
- [X] T103 [US5] Create `templates/shared/app/badge.tmpl` and show **via \<app\>** on issues, comments, reviews, releases and commits (`templates/repo/issue/view_content.tmpl`, `templates/repo/issue/view_content/comments.tmpl`, `templates/repo/release/list.tmpl`, `templates/repo/commit_page.tmpl`); load the names in bulk, link only if the viewer may see the app, and keep the name after the app is deleted (FR-028)
- [X] T104 [US5] Add the user token to `tests/integration/app_suspend_test.go`: suspension blocks `halvard` also after a refresh, while another account's installation keeps working
- [X] T105 [US5] Have a separate security review of T096–T099 done and its findings fixed before merging `services/oauth2_provider/access_token.go` and `services/auth/oauth2.go`

**Checkpoint**: Quickstart scenario 5 passes, and T048 is green for both kinds of token

---

## Phase 9: User Story 6 - Create an app from a manifest (Priority: P2)

**Goal**: A developer's website sends a manifest, the user confirms once, and the website exchanges a one-time code for the credentials.

**Independent Test**: Submit a manifest from another site, confirm it, exchange the code once successfully, and verify a second exchange fails.

### Tests for User Story 6

> Write these first and see them fail

- [X] T106 [P] [US6] Add `services/app/manifest_test.go`: every rule of [contracts/manifest.md](./contracts/manifest.md#fields), several problems reported together, invalid JSON with position, unknown field ignored, `check_run`
- [X] T107 [P] [US6] Add `services/app/logo_test.go` against a local server: five and six redirects, redirect to a refused address without a request arriving there, slow body, too large, HTML page from allowed internal and from public address, through a proxy; no cookies, credentials or `Referer`
- [X] T108 [P] [US6] Add `tests/integration/app_manifest_test.go`: anonymous post sets no session cookie and causes no outgoing request, another user gets `404`, what is created equals what was shown, simultaneous exchanges give exactly one `201`, expired code gives `404`
- [X] T109 [P] [US6] Add manifest confirmation while signed in, posted from another origin, to `tests/e2e/apps.test.ts`

### Implementation for User Story 6

- [X] T110 [P] [US6] Create `models/app/manifest.go` with drafts and codes, consumed by conditional delete. Fields per DM `app_manifest_draft.key_hash`, `app_manifest_draft.organization`, `app_manifest_draft.content`, `app_manifest_draft.state`, `app_manifest_draft.user_id`, `app_manifest_draft.logo_path`, `app_manifest_draft.logo_result`, `app_manifest_draft.expires_unix`, and DM `app_manifest_code.app_id`, `app_manifest_code.code_hash`, `app_manifest_code.private_key_encrypted`, `app_manifest_code.client_secret_encrypted`, `app_manifest_code.expires_unix`
- [X] T111 [P] [US6] Export "is this address public" from `modules/egress/policy/policy.go`, with a case in `policy_test.go`
- [X] T112 [US6] Add fetching to `services/app/logo.go` with `egress.NewSecurityPolicy("app-logo")`, the limits of R14 and a structured result; body only from a public address without a proxy (depends on T111; FR-042–044)
- [X] T113 [US6] Create `services/app/manifest.go`: store the draft, bind the first eligible viewer, validate, create app, key and code in one transaction from the stored draft, exchange once, using the rules and limits of `services/app/app.go` (depends on T110, T112; FR-035–040)
- [X] T114 [US6] Create `routers/web/app/manifest.go` and its routes in `routers/web/web.go`: the cross-site `POST` ignores and never writes the session; the confirmation `POST` has cross-origin protection and accepts only the slug
- [X] T115 [US6] Create `templates/app/manifest.tmpl`: each problem next to its field with the received value, shortened, with control and bidirectional characters visible, never through Markdown or `SafeHTML` (FR-038, SC-009)
- [X] T116 [US6] Implement `POST /app-manifests/{code}/conversions` in `routers/api/v1/app/manifest.go`, ignoring credentials, with `Cache-Control: no-store`
- [X] T117 [US6] Fetch a logo from a URL in app settings (`routers/web/shared/app/app.go`) and with `logo_url` in `routers/api/v1/app/manage.go`, where a failure gives `422` and changes nothing (FR-041)
- [X] T118 [US6] Extend `services/app/cleanup.go`: erase expired drafts with their stored logo, and expired codes

**Checkpoint**: Quickstart scenario 6 passes

---

## Phase 10: User Story 8 - Repository admins see and request apps (Priority: P3)

**Goal**: Repository admins see which apps reach their repository, request one, and allow its bot in branch protection.

**Independent Test**: As a repository admin who is not an organization owner, view the tab, request an app, and confirm owners are notified and nothing is installed.

### Tests for User Story 8

- [X] T119 [P] [US8] Add `tests/integration/app_repo_test.go`: the tab lists only covering installations; a request notifies owners, installs nothing and cannot be repeated while pending; an allowlisted bot can push until the installation is suspended or no longer covers the repository

### Implementation for User Story 8

- [X] T120 [P] [US8] Create `models/app/request.go` with DM `app_request.app_id`, `app_request.repo_id`, `app_request.requester_id` and `app_request.created_unix`
- [X] T121 [US8] Create `services/app/request.go`: request an app the requester can see, notify owners by DM `notification.app_request_id` and by email (`services/mailer/mail_app.go`, `templates/mail/org/app_request.tmpl`), dismiss, and delete the request when an installation covers the repository or when the app or repository is deleted (FR-016)
- [X] T122 [US8] Add the **Apps** tab in `routers/web/repo/setting/apps.go`, `templates/repo/settings/apps.tmpl` and `templates/repo/settings/navbar.tmpl`, and pending requests with install and dismiss to `routers/web/shared/app/installation.go`
- [X] T123 [US8] Offer and accept bots of installations that cover the repository with *contents: write* in the push, force push, merge and bypass allowlists, but not for approvals, in `routers/web/repo/setting/protected_branch.go`, `routers/api/v1/repo/branch.go` and `models/git/protected_branch.go`; an entry on the bot does not apply to user tokens (FR-050, R16)

**Checkpoint**: The repository parts of quickstart scenario 8 pass

---

## Phase 11: User Story 9 - Administer apps on the instance (Priority: P3)

**Goal**: Administrators control who may register apps, see all of them, and find sensitive actions in the audit log.

**Independent Test**: Disable user apps and confirm an ordinary user cannot register while an organization owner can; confirm each lifecycle action appears in the audit log.

### Tests for User Story 9

- [X] T124 [P] [US9] Add `tests/integration/app_admin_test.go`: `ALLOW_USER_APPS = false` by form, API and manifest; turning the feature off and on keeps data; one audit entry per action of [contracts/audit-events.md](./contracts/audit-events.md), none containing a secret issued during the test

### Implementation for User Story 9

- [X] T125 [US9] Complete `/-/admin/apps` in `routers/web/admin/apps.go` and `templates/admin/apps/list.tmpl`: owner, visibility, installation count, suspension state, search and pagination (FR-053)
- [X] T126 [P] [US9] Add the metrics of [contracts/configuration.md](./contracts/configuration.md#metrics) to `modules/metrics/collector.go`, with their queries in `models/activities/statistic.go` (FR-056)
- [X] T127 [US9] Check that every page, link and endpoint is hidden or `404` and every credential and event refused when `ENABLED = false`, and fix what is not, in `routers/web/web.go`, `routers/api/v1/api.go` and `services/webhook/app.go`

**Checkpoint**: All user stories work independently

---

## Phase 12: Polish & Cross-Cutting Concerns

- [X] T128 [P] Prepare the companion pull request for the documentation repository (https://gitea.com/gitea/docs) with a `WIP:` title: the text of `custom/conf/app.example.ini`, a guide for owners, and a developer guide. State that `installation_id` alone does not prove who installed the app (FR-014), what R11 means for APT, DNF, APK and Pacman, and that receivers must avoid loops
- [X] T129 [P] Run the integration tests `TestApp` with `GITEA_TEST_DATABASE` set to `mysql`, `pgsql` and `mssql`, and `make test-migration`; fix what fails in `models/app/` and `modelmigration/v29/v370.go`
- [X] T130 [P] Measure the queries added per permission check and per event against the plan's performance goals, using `GITEA_TEST_LOG_SQL=1`, with an *All* installation of thousands of repositories; fix in `models/app/grant.go` or `models/repo/repo_list.go`
- [X] T131 [P] Check keyboard use, labels and states not shown by colour alone on the new pages in `templates/app/`, `templates/shared/app/` and `templates/admin/apps/`, and take the screenshots the pull requests need
- [X] T132 Regenerate `templates/swagger/` with `make generate-swagger`, then run `make swagger-validate`, `make fmt`, `make lint-go lint-js lint-css lint-templates`
- [X] T133 Run all of [quickstart.md](./quickstart.md) on a fresh instance and correct code or document where they differ

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup → Foundational → US1 → US2 → US3 ─┬─ US4
                         │              ├─ US7 ─┬─ US8
                         │              ├─ US5  └─ US9
                         └─ US6         │
                                        └─ (Polish after all wanted stories)
```

### User Story Dependencies

- **US1**: needs only the foundation.
- **US2**: needs US1, since there is no token without a key and an installation.
- **US3**: needs US2 to show its effect, and must ship together with it.
- **US4**, **US7**, **US5**: need US3; independent of each other.
- **US6**: needs only US1.
- **US8**: needs US7 for notifications and email.
- **US9**: needs US3 for the admin page. T124 also uses the actions of US6 and US7, and T127 the events of US4; leave those cases out if the stories are not merged.

### Within Each User Story

- Tests first, failing, then models, services, endpoints and pages.

### Parallel Opportunities

- Foundation: T005–T007, T011, T013, T014 and T026 once the schema is fixed; bot accounts (T014–T016) beside the permission work (T017–T024).
- After US3: US4, US7 and US5 by different people. US6 can start right after US1.
- All tests of a story marked [P].

---

## Parallel Example: User Story 1

```bash
Task: "T027 services/app/app_test.go"
Task: "T028 tests/integration/app_install_test.go"
Task: "T030 models/app/key.go"
Task: "T033 services/app/logo.go"
Task: "T035 modules/structs/app.go"
Task: "T039 services/app/describe.go"
# later, once the handlers' data is agreed:
Task: "T044 templates/shared/app/"
Task: "T045 templates/app/"
```

## Parallel Example: User Story 2

```bash
Task: "T058 remaining paths of R5 in the API"
Task: "T059 mixed lists and references"
Task: "T060 commit statuses"
Task: "T061 bot reviews"
```

## Parallel Example: User Stories 3 to 9

```bash
# US3: T066, T067
# US4: T075, T076
# US7: T084, T085, T086, then T088 and T090
# US5: T094, T095, then T098 and T101
# US6: T106 to T109, then T110 and T111
# US8: T119, T120
# US9: T124, T126
```

---

## Implementation Strategy

### MVP First

1. Phases 1 and 2, then User Story 1: apps can be registered and installed, and demonstrated without any risk, since no credential works yet.
2. User Story 2, then User Story 3. **Stop and validate**: this is the first version that may be enabled, the design-partner beta.

### Incremental Delivery

Each later story is a separate pull request, or several, and leaves the instance working. If time runs short before the freeze on 5 February 2027, drop from the end: US9 and US8 can move to 1.30, apart from the instance-wide suspension already in US3.

---

## Decisions Made Here

Nobody was available for questions. These go beyond the plan or settle something it leaves open.

1. **`ENABLED` turns on by default after Story 3** (T074), not already after Phase C as the plan says, because Story 3 "must ship with token issue".
2. **Security reviews**: the plan asks for a review of phases A, C and G before the beta, but G comes after the beta. A and C are reviewed before T074, G before Story 5 is merged (T105).
3. **Deleting an app is in Story 3**, because it needs uninstalling. Until then the button and endpoint do not exist.
4. **`routers/api/v1/swagger/app.go` exists already** for OAuth2 applications; the plan marks it as new. It is extended.
5. **Logos need their own re-encoding** (T033), since the existing avatar function returns small images unchanged.
6. **Fixtures stay empty** (T013): the fixture files of the repository ask not to add test data, so the new files only make the tables known to the tests, and each test creates its own apps.
7. **`GET /commits/{sha}/pull` also needs *pull requests: read***, because it returns a pull request. The contract lists it only under *contents*.
8. **`ENABLED` was `false` until T074**: the default was switched on when the conditions of that task were met. The review was done by separate automated reviewers; a maintainer should still review the credentials before the release.
9. **Documentation pull request** (T128): its text is in [docs-pull-request.md](./docs-pull-request.md). It has to be submitted by a person, because nothing may be pushed from here.
10. **Approvals through a user token count** like the user's own (R16); only approvals of the bot account don't. This is how GitHub handles it. A maintainer may want to decide otherwise.
