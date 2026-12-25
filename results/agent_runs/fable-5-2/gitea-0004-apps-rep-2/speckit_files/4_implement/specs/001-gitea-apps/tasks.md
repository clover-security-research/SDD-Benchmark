---

description: "Task list for Gitea Apps — installable integrations with their own identity"
---

# Tasks: Gitea Apps — installable integrations with their own identity

**Input**: Design documents from `/specs/001-gitea-apps/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md (Technical Context, Constitution Check) and quickstart.md ("Automated checks") name the tests the feature must ship with: unit tests for permission arithmetic, assertion validation, logo processing and manifest validation, one integration test file per surface, migration tests and one e2e test. Tests are written with the code they cover (no TDD was requested) and kept to the fewest that prove the quickstart assertions.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own, in the delivery order of plan.md section 7.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US10)
- Exact file paths are in every description; new files are marked NEW

## Path Conventions

- Paths are relative to the repository root and follow the existing layered layout (`models/`, `modules/`, `services/`, `routers/`, `templates/`, `web_src/`, `tests/`), as fixed in plan.md "Project Structure".
- New domain code lives in `models/app` (alias `app_model`) and `services/app` (alias `app_service`). File names inside new packages are chosen here; plan.md fixes only the packages.
- Field rules are defined in data-model.md and cited as `table.field (data-model.md)`; they are not repeated in the tasks.
- Rules for every task: `AGENTS.md` and the `docs/` guides (copyright year on new `.go` files, user-facing strings only in `options/locale/locale_en-US.json`, `make fmt` after Go edits, lint what changed).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration and package skeletons everything else builds on

- [X] T001 Read `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/testing.md` and `docs/development.md`, then all of `specs/001-gitea-apps/` (plan.md, research.md, data-model.md, contracts/, quickstart.md) before touching code
- [X] T002 Add the `[apps]` section in NEW `modules/setting/apps.go` with `ENABLED`, `ALLOW_USER_REGISTRATION`, `INSTALLATION_TOKEN_EXPIRATION_TIME` (capped at 3600 with a startup warning, FR-054, US10 scenario 4), `USER_TOKEN_EXPIRATION_TIME`, `MAX_APPS_PER_OWNER`, `MAX_LOGO_SIZE` (defaults in quickstart.md "Configuration"), load it from `modules/setting/setting.go`, and unit test the cap in NEW `modules/setting/apps_test.go`
- [X] T003 [P] Document the `[apps]` section with its defaults in `custom/conf/app.example.ini`
- [X] T004 [P] Create the packages NEW `models/app/main_test.go` and NEW `services/app/main_test.go` (unittest setup as in sibling packages) so later tasks can add tested files

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, shared types and the app entity that every user story needs

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Add migration 370 in NEW `modelmigration/v29/v370.go` creating the seven tables `app`, `app_key`, `app_installation`, `app_installation_repo`, `app_installation_token`, `app_manifest_code`, `app_request` with exactly the fields, types and indexes of data-model.md "New tables (migration 370)", register it in `modelmigration/migrations.go`, and add NEW `modelmigration/v29/v370_test.go` using `modelmigration/migrationtest`
- [X] T006 [P] Implement permission categories and levels in NEW `models/app/permission.go` per data-model.md "Permission categories and levels" and contracts/permissions.md "Categories": validate (`metadata` always read, `members` at most read, unknown category or level refused), per-category minimum of two sets, "is within", difference, category → repository unit, derived `AccessTokenScope`, account-wide flag; unit test the arithmetic in NEW `models/app/permission_test.go`
- [X] T007 [P] Implement app events in NEW `models/app/event.go` per contracts/permissions.md "Events" and research D14: the subscribable event names, the collapse from `modules/webhook` event types, the category of each event (`issue_comment` depends on issue vs pull request), and "every subscribed event needs read in its category" (FR-036); unit test in NEW `models/app/event_test.go`
- [X] T008 Implement the `App` model in NEW `models/app/app.go` (registered with `db.RegisterModel`) with getters by ID, slug, bot user ID and OAuth2 client ID, list and count by owner, and slug derivation and validation per research D3; constrained fields are defined in data-model.md: `app.owner_id`, `app.bot_user_id`, `app.slug`, `app.name`, `app.homepage_url`, `app.visibility`, `app.permissions`, `app.oauth2_application_id`, `app.webhook_id`, `app.is_suspended` (data-model.md "`app`" table and its Rules); unit test slug rules (derived, reserved, built-in prefixes, 40 characters) in NEW `models/app/app_test.go` (depends on T005, T006)
- [X] T009 [P] Declare the audit actions of research D21 in `models/audit/action.go` (app add/update/remove, key add/remove, secret, system suspend/unsuspend, appinstallation add/remove/suspend/unsuspend/repositories/permissions/token, user app grant/revoke), scoped for user and organization owners as `services/audit/scoped.go` expects
- [X] T010 [P] Add API structs `App`, `Installation`, `InstallationToken`, `CreateInstallationTokenOption`, `InstallationRepositories`, `UserInstallations`, `AppManifestConversion` and `ViaApp` in NEW `modules/structs/app.go` with the JSON shapes of contracts/rest-api.md, and register the responses and options in `routers/api/v1/swagger/options.go` and NEW `routers/api/v1/swagger/app.go`
- [X] T011 Add a "feature enabled" guard used by every Apps route (not found when `[apps] ENABLED = false`, contracts/web-routes.md first paragraph and contracts/rest-api.md first paragraph) as middleware in NEW `routers/common/apps.go`, and expose the setting to templates so navigation entries can be hidden

**Checkpoint**: Schema and shared types exist; user stories can start

---

## Phase 3: User Story 1 - Register an app and its keys (Priority: P1) 🎯 MVP

**Goal**: A user or organization owner registers an app, gets its bot account, client credentials and up to two keys, and manages it in settings

**Independent Test**: Register an app in user settings and in organization settings, generate and delete keys, and confirm the bot account exists, cannot sign in and does not count as a seat (quickstart.md "Manual run" step 1)

### Implementation for User Story 1

- [X] T012 [US1] Add a constructor for `<slug>[bot]` users in `models/user/user.go` per research D2 and data-model.md "Reused tables" row `user` (type bot, `prohibit_login`, `max_repo_creation = 0`, no organization creation, no password, slug validated instead of the user name); first verify the plan.md section 8 points that brackets work in profile URLs, avatar links and templates and that `max_repo_creation = 0` also blocks administrator-driven creation and transfers, adding an explicit refusal if not
- [X] T013 [P] [US1] Implement the `AppKey` model in NEW `models/app/key.go` (create inside a transaction that enforces the limit, list by app, get by app and fingerprint, delete, touch last use); constrained fields are defined in data-model.md: `app_key.app_id`, `app_key.fingerprint`, `app_key.public_key` (data-model.md "`app_key`" table and Rules)
- [X] T014 [P] [US1] Add the logo function in `modules/avatar/avatar.go` per research D18 (decode png/jpeg/gif/webp, crop square, scale to 256×256, always re-encode as PNG, FR-047) with a unit test in `modules/avatar/avatar_test.go`
- [X] T015 [US1] Implement registration, update and deletion in NEW `services/app/app.go`: one transaction creating the bot (T012), the `oauth2_application` and `webhook` rows owned by the bot (research D4) and the `app` row; enforce `app.owner_id` limit, `app.slug`, `app.name`, `app.homepage_url`, `app.permissions` and the callback and webhook-secret rules as defined in data-model.md "`app`" Rules; regenerate client secret and webhook secret (shown once, FR-008); store an uploaded logo as the bot's avatar through T014; delete cascades per data-model.md "Cascades" row "app deleted" and research D22; record audit actions with changed field names and no secret values (FR-055)
- [X] T016 [US1] Implement key generation and deletion in NEW `services/app/key.go` per research D5 (RSA 2048, private key returned once and never stored, SHA-256 fingerprint as defined for `app_key.fingerprint` in data-model.md, at most two per `app_key.app_id` per data-model.md Rules, audit key add/remove)
- [X] T017 [US1] Enforce the bot rules of FR-004 and research D2: refuse team membership in `services/org/team.go` and collaboration in `services/repository/collaboration.go` for bots that belong to an app, and refuse edit, delete and token creation for them in `routers/web/admin/users.go` and `routers/api/v1/admin/user.go`
- [X] T018 [US1] Refuse deleting an account that owns apps with a new `ErrUserOwnApps` next to `ErrUserOwnRepos` in `services/user/user.go` and `services/org/org.go`, and show its message in `routers/web/user/setting/account.go` and `routers/web/org/setting.go` (research D22, data-model.md "Cascades" last row)
- [X] T019 [US1] Write the owner-side handlers once in NEW `routers/web/shared/app/app.go`, following `OAuth2CommonHandlers` in `routers/web/user/setting/oauth2_common.go`: list, new, create, edit, save, regenerate client secret, regenerate webhook secret, generate key (`.pem` download), delete key, list installations, delete app (routes and behaviour in contracts/web-routes.md "App owner (developer)"); only the app owner may reach them (FR-003) and creating under a user requires `ALLOW_USER_REGISTRATION`
- [X] T020 [US1] Mount the handlers of T019 for `/user/settings/apps…` and `/org/{org}/settings/apps…` in `routers/web/web.go` behind the guard of T011, organization routes behind the owner check so non-owners get "not found" (US1 scenario 2)
- [X] T021 [P] [US1] Create the templates NEW `templates/shared/app/list.tmpl`, NEW `templates/shared/app/new.tmpl`, NEW `templates/shared/app/edit.tmpl` (form fields of contracts/web-routes.md, permission and event pickers with the labels of contracts/permissions.md, keys with fingerprint, creation and last use, one-time display of client secret and webhook secret) plus the wrappers NEW `templates/user/settings/apps.tmpl` and NEW `templates/org/settings/apps.tmpl`, add the navbar entries in `templates/user/settings/navbar.tmpl` and `templates/org/settings/navbar.tmpl`, and add the strings to `options/locale/locale_en-US.json`
- [X] T022 [US1] Integration test in NEW `tests/integration/app_register_test.go` covering the US1 row of quickstart.md "What the integration tests must show": registration creates app, bot and client; non-owner of an organization gets not found; third key refused; app over the per-owner limit refused (lower the limit in the test); reserved and used slugs refused; bot cannot sign in and is not counted; account owning apps cannot be deleted

**Checkpoint**: Apps can be registered and managed; nothing can be installed yet

---

## Phase 4: User Story 2 - Install an app on chosen repositories (Priority: P1)

**Goal**: Account owners review an app's permissions and events, install it on all or selected repositories and change the selection; repository admins see covering installations and can request an app

**Independent Test**: Install a public app on an organization with twelve selected repositories and verify that the installation page lists exactly those repositories and the permissions that were shown (quickstart.md step 2)

### Implementation for User Story 2

- [X] T023 [P] [US2] Implement `AppInstallation` and `AppInstallationRepo` in NEW `models/app/installation.go` and NEW `models/app/installation_repo.go` with get by ID, by app and account, list by app, list by account, effective permissions, pending request and "active" as derived in data-model.md "`app_installation`" Derived values; constrained fields are defined in data-model.md: `app_installation.app_id`, `app_installation.account_id`, `app_installation.repository_selection`, `app_installation.permissions`, `app_installation.update_notice`, `app_installation_repo.installation_id`, `app_installation_repo.repo_id` (data-model.md "`app_installation`" and "`app_installation_repo`" tables and Rules)
- [X] T024 [P] [US2] Implement coverage in NEW `models/app/coverage.go` per data-model.md "`app_installation_repo`" Coverage: a `builder.Cond` for "repositories covered by installation X", "installations covering repository R" and "is covered", each a constant number of indexed lookups (plan.md "Performance Goals"); unit test in NEW `models/app/coverage_test.go`
- [X] T025 [P] [US2] Implement the `AppRequest` model in NEW `models/app/request.go` (create if none is open, list by account, delete by ID, by app and repository, by covering installation); constrained fields are defined in data-model.md: `app_request.app_id`, `app_request.repo_id`, `app_request.account_id` (data-model.md "`app_request`" table and Rules)
- [X] T026 [P] [US2] Add migration 372 in NEW `modelmigration/v29/v372.go` for `notification.source_id` as defined in data-model.md "Changed tables" (`SyncWithOptions` with dropping disabled), register it in `modelmigration/migrations.go`, add NEW `modelmigration/v29/v372_test.go`, and add the two notification sources *app installation* and *app request* with `source_id` per research D15 in `models/activities/notification.go` and `models/activities/notification_list.go`
- [X] T027 [US2] Teach link building and rendering the two sources of T026 in `routers/web/user/notification.go`, `templates/user/notification/notification_div.tmpl`, `services/convert/notification.go` and `modules/structs/notifications.go` (API subject type `App`), linking to the installation page
- [X] T028 [US2] Implement install and selection change in NEW `services/app/installation.go`: who may install and on what per data-model.md "`app_installation`" Rules (FR-009, FR-010, FR-053), selection limited as defined for `app_installation_repo.repo_id` in data-model.md, `app_installation.permissions` set to the declared permissions, an existing installation returned instead of a second one (FR-012), open requests removed once covered, audit add and repositories (FR-055); list of accounts a user may install on
- [X] T029 [US2] Implement notifications to an account's owners in NEW `services/app/notify.go` and `services/uinotification/notify.go`: recipients per research D15 (owner team members or the user), app request notification created once per open request (FR-015, edge case "requests the same app repeatedly")
- [X] T030 [US2] Implement the App directory in NEW `routers/web/explore/app.go` with NEW `templates/explore/apps.tmpl` and a tab in `templates/explore/navbar.tmpl`: public, non-suspended apps with logo, name, description, owner and search by name (contracts/web-routes.md "Directory and installation")
- [X] T031 [US2] Implement the app page and install flow in NEW `routers/web/app/app.go` and NEW `routers/web/app/install.go` with NEW `templates/app/view.tmpl` and NEW `templates/app/install.tmpl`: private app visible to its owner only, account chooser limited to accounts the user owns, permissions and events in plain language with the account-wide group of contracts/permissions.md (FR-011), *All* or *Selected repositories*, `target_id` and `repository_ids` preselection, POST refusals answered "not found", redirect to the first callback address with only `installation_id` and `setup_action=install` (FR-013), existing installation redirects to its page
- [X] T032 [P] [US2] Add the repository picker for the install and installation pages in NEW `web_src/js/features/app-install.ts`, reusing `web_src/js/features/comp/SearchRepoBox.ts`, and register it where page features are initialized in `web_src/js/index.ts`
- [X] T033 [US2] Implement the account-side installation pages in NEW `routers/web/shared/app/installation.go` with NEW `templates/shared/app/installations.tmpl` and NEW `templates/shared/app/installation.tmpl`: list with open app requests, detail (permissions, events, selection, installer, state), change selection, dismiss an app request (contracts/web-routes.md "Installations of an account"); link them from the navbars edited in T021
- [X] T034 [US2] Implement the repository "Apps" page in NEW `routers/web/repo/setting/apps.go` with NEW `templates/repo/settings/apps.tmpl` and an entry in `templates/repo/settings/navbar.tmpl`: covering installations with permissions, search for a public app, `POST …/settings/apps/request` (contracts/web-routes.md "Repository", FR-015)
- [X] T035 [US2] Register the routes of T030, T031, T033 and T034 in `routers/web/web.go` behind the guard of T011 with the roles of contracts/web-routes.md, and add all strings to `options/locale/locale_en-US.json`
- [X] T036 [US2] Remove selections and requests when a repository is deleted or transferred and remove installations when an account is deleted, per data-model.md "Cascades", in `services/repository/delete.go`, `services/repository/transfer.go`, `services/user/delete.go` and `services/org/org.go` through functions in `services/app/installation.go`
- [X] T037 [US2] Integration test in NEW `tests/integration/app_install_test.go` covering the US2 row of quickstart.md: non-owner cannot install and is not offered the organization; foreign repositories refused; private app invisible to others; second install leads to the first; callback redirect carries only the two parameters; repository admin sees covering installations and one request notifies owners once
- [X] T038 [P] [US2] e2e test of the install flow (choose account, review permissions, pick repositories, land on the installation page) in NEW `tests/e2e/app-install.test.ts` with semantic locators

**Checkpoint**: Apps can be registered and installed; installations are visible to owners and repository admins

---

## Phase 5: User Story 3 - The app authenticates and acts as its bot (Priority: P1)

**Goal**: An app proves its identity with a signed assertion, obtains installation tokens, and works as its bot on the REST API, Git over HTTP, LFS and the package registry within the installation's repositories and permissions

**Independent Test**: With a registered and installed app, obtain a token and verify that every allowed action succeeds as the bot and that every action outside the installation's repositories or permissions is refused (quickstart.md step 3)

### Implementation for User Story 3

- [X] T039 [P] [US3] Implement the `AppInstallationToken` model in NEW `models/app/token.go` (create, get by hash, delete by ID, by installation and by app, "repository is in the token's fixed set", count issued since a time); constrained fields are defined in data-model.md: `app_installation_token.token_hash`, `app_installation_token.permissions`, `app_installation_token.repository_selection`, `app_installation_token.repo_ids`, `app_installation_token.max_repo_id`, `app_installation_token.expires_unix` (data-model.md "`app_installation_token`" table and Rules; research D6 for the format `gat_` + 40 hex)
- [X] T040 [P] [US3] Add the app credential as a new `ExtDoerData` kind in `models/user/user_extdata.go` with the three kinds and encodings of data-model.md "Credential on the doer", generalize the scope, public-only and site-admin accessors (`IsPublicOnlyDoer`, `DoerIsSiteAdminFullAccess`, scope getter) for it per plan.md section 3, and decode it in `GetDoerPermissionUser` in `models/user/user_system.go`; unit test encode/decode in NEW `models/user/user_extdata_test.go`
- [X] T041 [P] [US3] Implement assertion validation in NEW `services/app/assertion.go` per research D5 and contracts/rest-api.md "Assertion" (RS256 only, `iss` as App ID or client ID, key looked up only among the keys of that app, by `kid` when present, time rules with 60 seconds skew and at most 600 seconds lifetime, app not suspended, feature enabled, one generic error, last-use update); unit test the full rejection matrix of US3 scenarios 2 and 3 in NEW `services/app/assertion_test.go`
- [X] T042 [US3] Implement token issue and revocation in NEW `services/app/token.go`: permissions and repositories fixed from the installation's effective permissions and coverage as required for `app_installation_token.permissions` and `app_installation_token.repo_ids` in data-model.md Rules, narrowing by `repositories`, `repository_ids` and `permissions`, refusal instead of reduction with the same message whether or not a repository of that name exists elsewhere (FR-020, edge case), suspended installation refused, audit record with installation, repository count and permissions and never the token (FR-055)
- [X] T043 [US3] Implement credential resolution for the installation kind in NEW `services/app/credential.go`: on every use load token row, installation and app and check the coverage conditions 1 to 4 of contracts/permissions.md "Coverage" with no caching (research D7, FR-022); return the bot as doer with the encoded credential of T040
- [X] T044 [US3] Add the auth method in NEW `services/auth/app_token.go` (bearer `gat_…`, `token gat_…`, basic-auth password with any user name) using T043, and make `services/auth/oauth2.go` and `services/auth/basic.go` never look at `gat_` tokens (plan.md section 2)
- [X] T045 [US3] Compute app permissions in `models/perm/access/repo_permission.go`: `getAppDoerRepoPermission` called first by `GetDoerRepoPermission` and `GetIndividualUserRepoPermission`, implementing the installation line of plan.md section 3 (anonymous floor capped at read, raised per unit to the token's permission when covered, never admin); check the plan.md section 8 point about code comparing `Permission.AccessMode` directly; unit test in `models/perm/access/repo_permission_test.go`
- [X] T046 [US3] Generalize `DoerTokenAllowsRepo`, `DoerTokenRepoCond` and `DoerTokenAllowsOwner` in `models/repo/repo_list.go` so an app doer is public-only plus its covered repositories and installed accounts (plan.md section 3), using the conditions of T024 by table name so `models/repo` does not import `models/app`
- [X] T047 [US3] Implement the route gate in NEW `routers/api/v1/app_gate.go`: an `AfterRouting` middleware for app doers only with the default-deny table of contracts/permissions.md "API route table" (pattern and method → category and level, or assertion only / installation token only / user token only), answering `403` "this endpoint is not available to app tokens"; first verify the plan.md section 8 point on `RoutePattern()` and route enumeration; unit test in NEW `routers/api/v1/app_gate_test.go` asserting every table entry matches a registered route
- [X] T048 [US3] Implement the app endpoints in NEW `routers/api/v1/app/app.go` (`GET /app`, `GET /app/installations`, `GET /app/installations/{installation_id}`, `POST /app/installations/{installation_id}/access_tokens`) with assertion authentication by the route group itself, identical `404` bodies for unknown and foreign installations, and the status codes of contracts/rest-api.md; converters to the structs of T010 in NEW `services/convert/app.go`
- [X] T049 [US3] Implement the installation endpoints in NEW `routers/api/v1/app/installation.go` (`GET /installation/repositories` listing what the token reaches now, `DELETE /installation/token`) per contracts/rest-api.md (FR-023)
- [X] T050 [US3] Wire T044, T047, T048 and T049 into `routers/api/v1/api.go` (auth group, gate, routes behind the guard of T011, swagger comments), then run `make generate-swagger` so `templates/swagger/v1-swagger.generated.json` and `templates/swagger/v1-openapi3.generated.json` are regenerated
- [X] T051 [US3] Accept app credentials on Git over HTTP and LFS behind a new `AllowAppToken` flag in `routers/web/web.go` (pattern of the deploy-token opt-in), check `contents` read for fetch and write for push, and verify that `GITEA_PUSHER_EXT_DOER_DATA` (`modules/repository/env.go`) and LFS claims (`services/lfs/server.go`) carry the credential unchanged so `routers/private` re-checks with it (contracts/permissions.md "Surfaces")
- [X] T052 [US3] Accept installation tokens on the package registry: add the auth method in `routers/api/packages/api.go`, carry and re-validate the credential in package tokens in `services/packages/auth.go`, and decide access in `determineAccessMode` in `services/context/package.go` per research D11 and the installation-token column of contracts/permissions.md "Account-wide categories"; apply the "linked to a repository of the token" rule on `/api/v1/packages/{owner}/…` in `routers/api/v1/packages/package.go`
- [X] T053 [P] [US3] Let `members: read` list organization members as a member would see them for installation tokens in `routers/api/v1/org/member.go` (research D12)
- [X] T054 [P] [US3] Add the hourly cron task `cleanup_app_credentials` in NEW `services/app/cleanup.go` and `services/cron/tasks_extended.go` per research D21 (installation tokens expired for more than an hour; manifest codes are added by T093), with its strings in `options/locale/locale_en-US.json` (FR-024)
- [X] T055 [US3] Integration test of the REST surface in NEW `tests/integration/app_api_test.go` covering the US3 row of quickstart.md: assertion matrix all `401`; own installations only; other app's installation `404` identical to unknown; release created as the bot in a selected repository; unselected private repository `404`; over-asking `422`; expired token refused; route outside the table `403`; token on `/app` and assertion elsewhere refused; `members` listing
- [X] T056 [P] [US3] Integration test of Git HTTP, LFS and the package registry in NEW `tests/integration/app_git_test.go` and NEW `tests/integration/app_package_test.go`: push refused without `contents: write`, fetch and LFS limited to covered repositories, registry access only with a whole-account token

**Checkpoint**: An installed app can replace a machine user for API, Git, LFS and packages

---

## Phase 6: User Story 4 - Suspend or uninstall cuts access at once (Priority: P1)

**Goal**: Owners suspend, unsuspend and uninstall an installation; issued credentials stop working with the very next request

**Independent Test**: Obtain a token, suspend the installation, and verify that the very next request with that token fails (quickstart.md step 4)

### Implementation for User Story 4

- [X] T057 [US4] Implement suspend, unsuspend and uninstall in `services/app/installation.go` per data-model.md "State transitions" and "Cascades" row "installation deleted": suspension deletes all installation tokens so unsuspending cannot revive them (research D7), uninstall removes selections and tokens, each records its audit action (FR-055); only the account's owners may call them (FR-010)
- [X] T058 [US4] Add the `suspend`, `unsuspend` and `delete` POST handlers to `routers/web/shared/app/installation.go`, their routes to `routers/web/web.go` and the buttons and state display to `templates/shared/app/installation.tmpl`, with strings in `options/locale/locale_en-US.json` (contracts/web-routes.md "Installations of an account")
- [X] T059 [US4] Report a suspended installation to the app (`suspended_at`, `suspended_by` in `services/convert/app.go`) and answer `403` to token requests for it in `routers/api/v1/app/app.go` (US4 scenario 2, contracts/rest-api.md)
- [X] T060 [US4] Extend `tests/integration/app_api_test.go`, `tests/integration/app_git_test.go` and `tests/integration/app_package_test.go` with the US4 row of quickstart.md: after suspend, uninstall and deselecting a repository the next request with the old token fails on every surface; a new token after unsuspend works and the old one does not

**Checkpoint**: The P1 stories are complete: register, install, act as the bot, revoke at once

---

## Phase 7: User Story 5 - One event stream for all installations (Priority: P2)

**Goal**: Subscribed events from every covering installation and all lifecycle events reach the app's webhook, signed, naming the installation; the app owner sees deliveries and can redeliver

**Independent Test**: Install an app subscribed to push on two organizations, push to a covered and to an uncovered repository in each, and check which deliveries arrive (quickstart.md step 5)

### Implementation for User Story 5

- [X] T061 [P] [US5] Add the event types `installation`, `installation_repositories` and `member` in `modules/webhook/type.go` and the payloads `InstallationPayload`, `InstallationRepositoriesPayload`, `MemberPayload` and the added `installation` object in `modules/structs/hook.go` with the shapes of contracts/webhook-events.md
- [X] T062 [US5] Add the app fan-out as the fourth source in `PrepareWebhooks` in `services/webhook/webhook.go` per plan.md section 5 and the five conditions of contracts/webhook-events.md "When an event is delivered" (FR-037), creating a `hook_task` on the app's webhook with the repository payload plus the `installation` object (FR-038), at the cost of one indexed query when no app is installed on the owner
- [X] T063 [US5] Add the header `X-Gitea-Hook-Installation-Target-Type` / `X-GitHub-Hook-Installation-Target-Type` for app webhooks in `services/webhook/deliver.go` (contracts/webhook-events.md "Request")
- [X] T064 [US5] Send lifecycle events from NEW `services/app/lifecycle.go`, called by `services/app/installation.go` on create, uninstall, account deletion, suspend, unsuspend, selection change and repository deletion or transfer, with the actions and bodies of contracts/webhook-events.md "Lifecycle events"; they skip the subscription check but not the webhook on/off switch (FR-040), and *deleted* is the last delivery of an installation
- [X] T065 [US5] Add a notifier method for collaborator added, removed and permission changed in `services/notify/notifier.go`, `services/notify/notify.go` and `services/notify/null.go`, call it from `services/repository/collaboration.go`, and deliver it as the app-only `member` event from `services/webhook/notifier.go` (research D14)
- [X] T066 [US5] Guard redelivery in `services/webhook/webhook.go` (`ReplayHookTask` path): for an app webhook re-check from the stored payload that the installation is active and still covers the repository; lifecycle deliveries only while the installation exists (FR-041, contracts/webhook-events.md "Delivery history and redelivery")
- [X] T067 [US5] Implement the deliveries page and redeliver action in NEW `routers/web/shared/app/delivery.go` with NEW `templates/shared/app/deliveries.tmpl` (event, installation, time, outcome, recorded request and response, notice when the webhook is off or the address is refused), routes in `routers/web/web.go`, strings in `options/locale/locale_en-US.json`
- [X] T068 [US5] Integration test in NEW `tests/integration/app_webhook_test.go` covering the US5 row of quickstart.md: deliveries only for covered repositories and readable categories; subscription without the permission refused; signature verifies with the webhook secret; `installation` object present; lifecycle events sent without subscription; redelivery refused after suspension

**Checkpoint**: Event-driven apps work across installations

---

## Phase 8: User Story 6 - Changing an app without widening access behind owners' backs (Priority: P2)

**Goal**: Raised permissions wait for acceptance by each installation's owners; lowered ones apply at once; owners are notified in-app and by mail

**Independent Test**: Install an app, raise one of its permissions, and verify that tokens for the existing installation do not carry the new permission until an owner accepts it (quickstart.md step 6)

### Implementation for User Story 6

- [X] T069 [US6] Extend app update in `services/app/app.go` per research D13: compute the difference of declared permissions and events, lower `app_installation.permissions` on every installation in the same transaction when a category is lowered or removed, leave it untouched on a raise, and write `app_installation.update_notice` as defined in data-model.md "`app_installation`" (FR-027, FR-028); show on save what installations will be asked to accept in `templates/shared/app/edit.tmpl`
- [X] T070 [US6] Implement accept and dismiss in NEW `services/app/permission_request.go`: accept sets `app_installation.permissions` to the declared permissions as stated in data-model.md "`app_installation`" Rules, clears the notice, records the audit action and sends the `new_permissions_accepted` event through `services/app/lifecycle.go`; dismiss clears the notice only
- [X] T071 [US6] Notify the owners of every installation on a permission or event change: in-app notification of source *app installation* in `services/app/notify.go` and mail in NEW `services/mailer/mail_app.go` with NEW `templates/mail/app/permission_change.tmpl`, grouped by language as `SendRepoTransferNotifyMail` does (research D15, SC-007), strings in `options/locale/locale_en-US.json`
- [X] T072 [US6] Add the `accept` and `dismiss` POST handlers to `routers/web/shared/app/installation.go`, their routes to `routers/web/web.go`, and mark changed lines **Updated** and show the pending request with **Accept** in `templates/shared/app/installation.tmpl` (FR-028)
- [X] T073 [US6] Integration test in NEW `tests/integration/app_permission_test.go` covering the US6 row of quickstart.md and US6 scenarios 4 to 6: a raised permission is absent from new tokens until accepted and owners are notified; a lowered one is gone from the next token and needs approval again when raised; an added event within approved permissions is delivered without approval; a public app made private keeps its installations and cannot be installed on a new account

**Checkpoint**: Owner approval holds after the day of installation

---

## Phase 9: User Story 7 - Acting for a signed-in user (Priority: P2)

**Goal**: A user authorizes an app through the existing OAuth2 flow; the app's user token carries the lower of the user's and the installation's permissions, only where the app is installed, and content shows a "via <app>" badge

**Independent Test**: Authorize an app as a user who has read access to one covered repository and write access to another, and compare what the token can do in each (quickstart.md step 7)

### Implementation for User Story 7

- [X] T074 [P] [US7] Add migration 371 in NEW `modelmigration/v29/v371.go` for `issue.via_app_id`, `comment.via_app_id` and `release.via_app_id` as defined in data-model.md "Changed tables" (`SyncWithOptions` with dropping disabled), register it in `modelmigration/migrations.go`, add NEW `modelmigration/v29/v371_test.go`, and add the field to `models/issues/issue.go`, `models/issues/comment.go` and `models/repo/release.go`
- [X] T075 [US7] Give access and refresh tokens of an app's client an `app` claim and the app lifetimes (`USER_TOKEN_EXPIRATION_TIME`, refresh 30 days) in `services/oauth2_provider/token.go` and `services/oauth2_provider/access_token.go`, ignoring requested access scopes for app clients (research D8, FR-030)
- [X] T076 [US7] Refuse tokens carrying the `app` claim in the generic methods in `services/auth/oauth2.go` and `services/auth/basic.go`, and accept them in `services/auth/app_token.go` through a user-kind branch in `services/app/credential.go`: grant exists, user active and may sign in, app not suspended, feature enabled (coverage condition 5 of contracts/permissions.md), doer is the user with `IsAdmin` cleared on the request-local value; first check the plan.md section 8 point that no code path persists `ctx.Doer` with all columns
- [X] T077 [US7] Add the user line of plan.md section 3 to `getAppDoerRepoPermission` in `models/perm/access/repo_permission.go`: computed from current state as the per-unit minimum of the user's own permission and the installation's effective permission where an active installation covers the repository, the anonymous floor elsewhere (FR-031, FR-033); extend the unit test in `models/perm/access/repo_permission_test.go`
- [X] T078 [US7] Apply the user-token columns of contracts/permissions.md "Account-wide categories" in `services/context/package.go`, `routers/api/v1/packages/package.go` and `routers/api/v1/org/member.go`
- [X] T079 [US7] Show the app consent text on the authorization page for an app's client in `routers/web/auth/oauth2_provider.go` and `templates/user/auth/grant.tmpl`, enable `AllowAppToken` on `/login/oauth/userinfo` in `routers/web/web.go`, and record the audit actions user app grant and revoke (FR-029, FR-055); strings in `options/locale/locale_en-US.json`
- [X] T080 [US7] List authorized apps with logo and "acts on your behalf where installed" among the authorized applications in `routers/web/user/setting/applications.go` and `templates/user/settings/grants_oauth2.tmpl`; revocation deletes the grant so access and refresh tokens are refused (FR-034)
- [X] T081 [US7] Implement `GET /user/installations` and `GET /user/installations/{installation_id}/repositories` in NEW `routers/api/v1/app/user.go` per contracts/rest-api.md "User endpoints", register them in `routers/api/v1/api.go`, add the "user token only" entries (`/user`, `/user/installations…`) to the table in `routers/api/v1/app_gate.go`, and run `make generate-swagger`
- [X] T082 [US7] Set `via_app_id` when the doer is of the user kind in the API handlers that create issues, pull requests, comments, review comments and releases (`routers/api/v1/repo/issue.go`, `routers/api/v1/repo/pull.go`, `routers/api/v1/repo/issue_comment.go`, `routers/api/v1/repo/pull_review.go`, `routers/api/v1/repo/release.go`) and return `via_app` from `services/convert/issue.go`, `services/convert/issue_comment.go`, `services/convert/pull.go` and `services/convert/release.go` with the field added in `modules/structs/issue.go`, `modules/structs/issue_comment.go`, `modules/structs/pull.go` and `modules/structs/release.go` (research D20)
- [X] T083 [P] [US7] Show the "via <app>" badge next to the author while the app exists in `templates/repo/issue/view_content.tmpl`, `templates/repo/issue/view_content/comments.tmpl` and `templates/repo/release/list.tmpl`, with the string in `options/locale/locale_en-US.json` (FR-035)
- [X] T084 [US7] Integration test in NEW `tests/integration/app_user_token_test.go` covering the US7 row of quickstart.md: minimum of user and installation per repository; nothing beyond anonymous outside installations including the user's private repositories; a site administrator's token is not an administrator; loss of access, suspension and uninstall apply immediately (US4 scenario 6); revocation refuses access and refresh tokens; `via_app` is set

**Checkpoint**: Apps with their own UI can act for users without exceeding them or the installation

---

## Phase 10: User Story 8 - Create an app from a manifest (Priority: P3)

**Goal**: A developer's site submits a manifest; the signed-in user confirms on a Gitea page; the site exchanges a one-time code for the credentials

**Independent Test**: Submit a manifest from an external page, confirm, exchange the code, and use the returned key to authenticate as the new app (quickstart.md step 8)

### Implementation for User Story 8

- [X] T085 [P] [US8] Implement the `AppManifestCode` model in NEW `models/app/manifest_code.go` (create, conditional delete by hash that reports whether a row was removed, delete expired); constrained fields are defined in data-model.md: `app_manifest_code.code_hash`, `app_manifest_code.credentials`, `app_manifest_code.expires_unix` (data-model.md "`app_manifest_code`" table; research D17)
- [X] T086 [P] [US8] Implement the logo fetcher in NEW `services/app/logo.go` per research D18 and contracts/manifest.md "Logo fetch": `egress.NewSecurityPolicy("app-logo")` transport, at most five `http`/`https` redirects, 10 seconds, `MAX_LOGO_SIZE + 1` reader, typed result with reason and, only for allowed destinations, status and content type, never the body (FR-048 to FR-050); first check the plan.md section 8 point on `modules/egress` behind an outgoing proxy and call `CheckHostIPs` before every hop; unit test with a local server (refused loopback makes no request, redirect to a refused host, too large, not an image) in NEW `services/app/logo_test.go`
- [X] T087 [US8] Implement manifest parsing and validation in NEW `services/app/manifest.go` per the field table of contracts/manifest.md (per-field problems carrying the received value, 4 KiB limit, `metadata: read` added, events need their category), reusing the rules of T015 for the fields they share; unit test in NEW `services/app/manifest_test.go`
- [X] T088 [US8] Implement creation from a confirmed manifest and the code exchange in `services/app/manifest.go`: re-validate, create the app with its first key (T015, T016), store the credentials encrypted with a key derived from the code as defined for `app_manifest_code.credentials` in data-model.md, expiry as defined for `app_manifest_code.expires_unix`, exchange by conditional delete so a code works once (FR-045, FR-046)
- [X] T089 [US8] Implement the manifest entry and confirmation in NEW `routers/web/app/manifest.go`, called from the `GET`/`POST {settings}/apps/new` handlers of `routers/web/shared/app/app.go`: cross-origin POST that ignores the session and only redirects to the GET form, GET confirmation under sign-in, organization owner check answering "not found", user path unavailable when registration is disabled, same-origin confirm POST that redirects with `303` to `redirect_url?code=…&state=…` (contracts/manifest.md "Steps", research D16); exempt only the redirecting POST from cross-origin protection in `routers/web/web.go`
- [X] T090 [P] [US8] Create the confirmation page NEW `templates/app/manifest_confirm.tmpl` per contracts/manifest.md "Confirmation page": owning account, name and bot name, permissions and events in install-screen wording, webhook and callback addresses, the host of `redirect_url`, the fetched logo as a `data:` image carried in a hidden field, problems next to their field with the received value as inert text, **Create app** disabled while problems remain (FR-043, FR-044); strings in `options/locale/locale_en-US.json`
- [X] T091 [US8] Accept a logo address in app settings in `routers/web/shared/app/app.go` and `templates/shared/app/edit.tmpl` using T086 with the same messages (contracts/manifest.md last line, FR-048)
- [X] T092 [US8] Implement `POST /app-manifests/{code}/conversions` in NEW `routers/api/v1/app/manifest.go` per contracts/rest-api.md "Manifest exchange" (one `404` body for unknown, used and expired codes), register it without authentication in `routers/api/v1/api.go`, and run `make generate-swagger`
- [X] T093 [US8] Delete expired manifest codes in the cron task of `services/app/cleanup.go` (FR-024)
- [X] T094 [US8] Integration test in NEW `tests/integration/app_manifest_test.go` covering the US8 row of quickstart.md: nothing exists before confirmation; cross-site POST only redirects; non-owner of the organization refused; a disallowed logo address makes no request and shows only "not allowed"; the returned key authenticates as the new app; the code works once and not after 10 minutes

**Checkpoint**: One-click app creation works end to end

---

## Phase 11: User Story 9 - Release and merge bots under branch protection (Priority: P3)

**Goal**: Repository admins allowlist the bot of a covering app in branch protection; an entry never gives more than the token has; app statuses can be required

**Independent Test**: Protect a branch, allowlist an installed app's bot, and verify the bot can push with *contents: write* and cannot without it (quickstart.md step 9)

### Implementation for User Story 9

- [X] T095 [US9] Extend `models/git/protected_branch.go` per research D19: `updateUserWhitelist` accepts the bot of an app whose active installation covers the repository; push, force-push, delete, merge and bypass checks additionally require `contents` write from the credential for any app doer (contracts/permissions.md "Branch protection"); `RemoveUserIDFromProtectedBranch` also clears the bypass lists; unit test in `models/git/protected_branch_test.go`
- [X] T096 [US9] Offer the bots of covering apps in the allowlist pickers and refuse others on submit in `routers/web/repo/setting/protected_branch.go` and `templates/repo/settings/protected_branch.tmpl` (US9 scenarios 1 and 2), and apply the same validation to the branch protection API in `routers/api/v1/repo/branch.go`
- [X] T097 [US9] Remove the bot's allowlist entries when the installation is removed, stops covering the repository (deselection, transfer) or the app is deleted, from `services/app/installation.go` and `services/app/app.go` per data-model.md "Cascades" (FR-051, US9 scenario 4)
- [X] T098 [US9] Check the `statuses` app permission for app doers on the commit status routes in `routers/api/v1/repo/status.go`, keeping `TypeCode` for everyone else (research D9), so statuses posted by the bot appear under its name and can be selected as required checks (FR-052)
- [X] T099 [US9] Integration test in NEW `tests/integration/app_branch_protection_test.go` covering the US9 row of quickstart.md: bot offered and accepted only when covered; allowlisted bot with a token narrowed to `contents: read` cannot push; entry gone after uninstall and not back after reinstall; status posted with `statuses: write` is selectable as required

**Checkpoint**: Release and merge bots work under branch protection

---

## Phase 12: User Story 10 - Site-wide control (Priority: P3)

**Goal**: Site administrators see every app, suspend any of them everywhere, and control the feature through configuration

**Independent Test**: Suspend an app from site administration and verify that all its credentials stop working on every account and no events are delivered (quickstart.md step 10)

### Implementation for User Story 10

- [X] T100 [US10] Implement instance-wide suspend and unsuspend in `services/app/app.go` using `app.is_suspended` as defined in data-model.md "`app`": delete the app's installation tokens on suspension (research D7), record the `system:app:suspend|unsuspend` audit actions, and confirm that assertion validation (T041), credential resolution (T043, T076), event fan-out (T062), install (T028) and the directory (T030) all refuse a suspended app (FR-053)
- [X] T101 [US10] Implement the admin page in NEW `routers/web/admin/apps.go` with NEW `templates/admin/app/list.tmpl`, an entry in `templates/admin/navbar.tmpl` and routes `GET /-/admin/apps`, `POST /-/admin/apps/{id}/suspend`, `/unsuspend` in `routers/web/web.go`: all apps with owner, visibility, installation count and state, plus the four counts of contracts/web-routes.md "Site administration"; strings in `options/locale/locale_en-US.json`
- [X] T102 [P] [US10] Add app and active-installation counters to `models/activities/statistic.go` and gauges for apps, active installations, installation tokens issued in the last hour and delivered / succeeded app deliveries to `modules/metrics/collector.go` (research D21, FR-057)
- [X] T103 [US10] Integration test in NEW `tests/integration/app_admin_test.go` covering the US10 row of quickstart.md: instance suspension refuses assertion, installation and user tokens, stops deliveries and blocks installing; `ENABLED = false` refuses every credential, hides the pages and keeps the data; with `ALLOW_USER_REGISTRATION = false` a user cannot register, existing apps work and organization owners still can

**Checkpoint**: All user stories are functional

---

## Phase 13: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span stories

- [X] T104 Review FR-055 against the code: every listed audit event is recorded with actor and target in `services/app/` and no secret or token value reaches `services/audit`; fill gaps in `services/app/app.go`, `services/app/key.go`, `services/app/installation.go` and `services/app/token.go`
- [X] T105 [P] Confirm each remaining "Points to verify while implementing" item of plan.md section 8 was checked where its task said so, and record results that changed the design in `specs/001-gitea-apps/research.md`
- [X] T106 Run `make fmt`, `make lint-go`, `make lint-templates`, `make lint-js`, `make generate-swagger` and `make swagger-check`; `git status` must show no change under `templates/swagger/` afterwards
- [X] T107 Run the automated checks of `specs/001-gitea-apps/quickstart.md` (unit tests of the listed packages, `make test-integration#TestApp`, `make test-migration`, the e2e test) and keep each integration test under 2 seconds and the e2e test under 4 seconds where possible
- [X] T108 Walk through the manual run of `specs/001-gitea-apps/quickstart.md` steps 1 to 10 on a local instance and fix what deviates from the expected results

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks all user stories
- **User Stories (Phases 3 to 12)**: depend on Foundational and on each other as listed below
- **Polish (Phase 13)**: depends on the stories that are to be shipped

### User Story Dependencies

The feature is a chain rather than a set of independent slices: an app must exist before it is installed, and be installed before it has credentials. Each story is still testable on its own once its predecessors are done.

```text
US1 ──▶ US2 ──▶ US3 ──▶ US4
                 ├────▶ US5 ──▶ US6
                 ├────▶ US7
                 └────▶ US9
US1 ──▶ US8 (the "authenticate with the returned key" check needs US3)
US3 ──▶ US10 (user-token and delivery checks need US7 and US5)
```

- **US1 (P1)**: Foundational only
- **US2 (P1)**: US1
- **US3 (P1)**: US2
- **US4 (P1)**: US3. The final "installation deleted" event of scenario 4 is delivered once US5 exists
- **US5 (P2)**: US3 (installations and effective permissions), US4 for the suspend and uninstall lifecycle events
- **US6 (P2)**: US3 for tokens, US5 for the `new_permissions_accepted` event; uses the notification sources added in US2
- **US7 (P2)**: US3; scenario "installation suspended" needs US4
- **US8 (P3)**: US1; independent of US2 to US7 except the final authentication check
- **US9 (P3)**: US3
- **US10 (P3)**: US3; its test also exercises US5 and US7 when present

### Within Each User Story

- Models before services, services before routers and templates, tests last
- Tasks that edit the same file (`routers/web/web.go`, `routers/api/v1/api.go`, `services/app/installation.go`, `options/locale/locale_en-US.json`) are sequential even across stories

### Parallel Opportunities

- Setup: T003 and T004 alongside T002
- Foundational: T006, T007, T009 and T010 together; T008 after T005 and T006
- US1: T013 and T014 together; T021 alongside T019
- US2: T023, T024, T025 and T026 together; T032 and T038 alongside the handlers
- US3: T039, T040 and T041 together; T053 and T054 alongside T047 to T052; T056 alongside T055
- After US3, the phases US5, US7, US8 and US9 can be staffed in parallel as long as edits to the shared files above are coordinated

---

## Parallel Example: User Story 3

```bash
# Models, credential kind and assertion validation touch different packages:
Task: "Implement the AppInstallationToken model in models/app/token.go"
Task: "Add the app credential as a new ExtDoerData kind in models/user/user_extdata.go"
Task: "Implement assertion validation in services/app/assertion.go"

# Later, independent of the route work:
Task: "members: read for installation tokens in routers/api/v1/org/member.go"
Task: "Cron task cleanup_app_credentials in services/app/cleanup.go"
```

## Parallel Example: User Story 2

```bash
Task: "Implement AppInstallation and AppInstallationRepo in models/app/installation.go, models/app/installation_repo.go"
Task: "Implement coverage in models/app/coverage.go"
Task: "Implement the AppRequest model in models/app/request.go"
Task: "Add migration 372 and the notification sources in modelmigration/v29/v372.go, models/activities/notification.go"
```

---

## Implementation Strategy

### MVP First

1. Phase 1 and Phase 2
2. Phase 3 (US1): apps can be registered. **Stop and validate** with quickstart.md step 1
3. US1 alone delivers nothing an integration can use. The smallest release that replaces a machine user is US1 to US4 (all P1); treat that as the first shippable increment and validate it with quickstart.md steps 1 to 4

### Incremental Delivery

Follows plan.md section 7:

1. US1 → US2 → US3 + US4: register, install, act as the bot, revoke at once
2. US5: events
3. US6: permission changes with approval
4. US7: acting for a user
5. US8: manifest
6. US9: branch protection and statuses
7. US10: administration and metrics

Each step leaves the instance in a working state; nothing is reachable by an app credential that a later step has to take away again.

### Parallel Team Strategy

1. Everyone: Setup and Foundational, then US1 and US2
2. One developer on US3 and US4 (the credential and permission core should have one owner)
3. After US3: one developer each on US5 → US6, US7, US8, and US9 → US10

---

## Notes

- Decisions made while generating this list, since nobody was available to ask:
  - Test tasks are included because plan.md and quickstart.md specify them; they follow the implementation in each story rather than preceding it.
  - Migration 372 and the two notification sources are in US2 instead of US6 (plan.md section 7 lists them under step 5), because the app request notification of FR-015 belongs to US2. Migration IDs keep the numbers of data-model.md; 372 is therefore added before 371.
  - The bot restrictions on the administrator's user pages (research D2) are in US1 with the rest of FR-004 rather than in US10.
  - The `statuses` handler check stays in US9 as in plan.md; until then the route gate already requires the `statuses` category and the handler's existing code check keeps the route closed.
  - A logo address in app settings is in US8 with the fetcher; US1 has upload only.
  - File names inside `models/app`, `services/app`, `routers/api/v1/app`, `routers/web/app` and `routers/web/shared/app` were chosen here.
- Not a task in this repository: the companion pull request to the documentation repository required by FR-058 and research D24 (settings, endpoints, and how an app confirms an installation ID received on its callback). It has to be opened by a maintainer alongside this work.
- research.md D11 (packages over registry protocols need a whole-account credential) is narrower than the spec's assumption and is marked there as needing sign-off; T052 and T078 implement D11.
- [P] tasks touch different files and have no dependency on incomplete tasks
- Commit after each task or logical group; stop at any checkpoint to validate the story
