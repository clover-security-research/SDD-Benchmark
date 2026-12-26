---

description: "Task list for Gitea Apps — installable integrations with their own identity"
---

# Tasks: Gitea Apps — installable integrations with their own identity

**Input**: Design documents from `/specs/001-gitea-apps/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but its success criteria SC-005, SC-006 and SC-007 are defined "in testing", and plan.md / research D22 / quickstart.md name the test suites. Test tasks therefore follow the implementation of each story (not test-first) and are limited to what research D22 lists.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Existing Go monolith, paths relative to the repository root, layered `cmd → routers → services → models → modules` (plan.md "Project Structure"). New packages: `models/app`, `services/app`, `routers/api/v1/app`, `routers/web/app`, `routers/web/shared/app`. File names inside new packages are chosen here; existing files were checked to exist in this checkout.

Abbreviations used in tasks: **D*n*** = decision *n* in research.md, **FR-*n*** / **US*n*-*m*** = requirement / acceptance scenario in spec.md, **data-model.md `Entity.field`** = the canonical field definition in data-model.md (constraints are not repeated here).

## Decisions taken while generating tasks

Nobody was available to answer questions; these were decided here.

- **Tests are included** (see above), written after the code of each story.
- **All ten tables and the migration are foundational**, because data-model.md puts them in one migration (ID 370) and the model structs must match it. Queries and business logic stay in the story that needs them.
- **`.specify/memory/constitution.md` is the unfilled template**; as in plan.md, `AGENTS.md` and `docs/` are the binding rules.
- **Story dependencies are kept where the design requires them** (an app must exist before it can be installed, and so on); they are listed under "User Story Dependencies" instead of being hidden behind stubs.
- **User documentation (FR-053)**: this checkout's `docs/` holds contributor guides only. T003 and T114 cover `custom/conf/app.example.ini` and the API description, and T114 adds the app-developer workflow as `docs/apps.md`; a maintainer may want it in the external documentation site instead.

## Decisions taken while implementing

Nobody was available to answer questions; these were decided during `/speckit-implement`.

- **Client of an app**: the OAuth2 application of an app belongs to the app's bot account, so it never shows up among the owner's own OAuth2 applications. The consent page names the app and its owner instead.
- **Web handlers**: the shared handlers in `routers/web/shared/app` are registered directly for users and organizations (no per-owner wrapper files); each owner type has one shell template which includes `shared/app/page`. Keys are managed on the app's edit page.
- **T044**: the repository selection works with the template alone, so no `web_src/js/features/app-install.ts` was added.
- **Public content for app credentials** means readable without signing in, which is stricter than "any signed-in user".
- **Packages**: an installation on *selected repositories* reaches only packages linked to one of them; publishing a new package needs *all repositories*. The container and Conan registries are closed to app credentials because they mint their own registry tokens.
- **Permissions**: *pull requests* also yields the issue scope, since pull requests are issues in the API. Site administrators count as owners of every organization. The slug `manifest` is reserved. The homepage address is required.
- **Events**: comments on pull requests and reviews are delivered as `pull_request_review`; fork, wiki, package and workflow events are not delivered to apps. The `member` event is sent for repository collaborators and its sender is the signed-in user of the request.
- **Issue search**: the site-administrator shortcut is switched off for app credentials only, other scoped tokens are unchanged.
- **Member lists**: an organization whose member list is private to members is not readable by a bot, which is no member.
- **User-acting tokens**: requested scopes are dropped when the grant is stored. A token is refused (`401`) while the app is suspended or the feature is off.
- **App notices** in the notification list link to the installation page (or the install page for a request). The API reports them with subject type `App`. They are removed with the account they are about.
- **Attribution label** is shown on issues, comments, releases and the commit lists of a repository; the commit lists of pull requests and comparisons do not show it.
- **Branch protection**: covering bots are offered for the push, force-push, deletion, merge and bypass lists, not for the approval list.
- **T110**: the admin dashboard has no counters section, so the numbers are shown at the top of the admin **Apps** page and exported as metrics (`gitea_apps`, `gitea_app_installations`, `gitea_app_tokens_issued`, `gitea_app_deliveries`).
- **T111**: audit messages come from the templates in `models/audit/action.go`; `services/audit/message.go` needed no change.
- **T113**: profile and avatar links already escape the name (covered by `TestAppRegistration`). `@slug[bot]` is not recognised as a mention, so it neither links nor notifies; this was left as is.
- **Existing test changed**: `TestAPIAdminAccessAndSSHKeys` counted 30 cron tasks; it now expects 31 and asks for them in one page.
- **T117**: the nine manual scenarios of quickstart.md were not clicked through by hand; each is covered by an integration test named `TestApp*`. The e2e test `tests/e2e/app-install.test.ts` was run with `make test-e2e` and passes in Chromium, Firefox and WebKit.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration and the feature switch everything else reads

- [X] T001 Read `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/testing.md`, `docs/development.md` and `AGENTS.md` before touching code; they are the gates listed in specs/001-gitea-apps/plan.md "Constitution Check"
- [X] T002 Add the `[apps]` settings (keys and defaults in contracts/web-ui.md "Configuration"; a lifetime above one hour for `INSTALLATION_TOKEN_LIFETIME` is a startup error, D19) in modules/setting/apps.go and load them from `loadCommonSettingsFrom` in modules/setting/setting.go
- [X] T003 [P] Document the `[apps]` section in custom/conf/app.example.ini

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Entities, migration, permission math, bot user creation and audit actions (plan.md build order step 1)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 [P] Implement the `PermissionSet` value type with `Min`, `Exceeds`, `Diff`, `ToUnitModes` (D6) and `ToTokenScope` (D5 layer 1), with allowed keys and levels per data-model.md "PermissionSet", in models/app/permission.go, with table-driven unit tests in models/app/permission_test.go
- [X] T005 [P] Implement the `EventSet` value type with the event → required category mapping (D11) and validation against a `PermissionSet` per data-model.md "EventSet", in models/app/event.go, with unit tests in models/app/event_test.go
- [X] T006 [P] Create the `App` model in models/app/app.go with fields and indexes per data-model.md `App.id`, `App.owner_id`, `App.name`, `App.slug`, `App.bot_user_id`, `App.oauth2_application_id`, `App.homepage_url`, `App.description`, `App.is_public`, `App.permissions`, `App.events`, `App.webhook_url`, `App.webhook_secret_encrypted`, `App.webhook_active`, `App.suspended_unix`; register it with `db.RegisterModel`; import only `models/db`, `models/perm`, `models/unit` and `modules/*` (D1)
- [X] T007 [P] Create the `AppKey` model in models/app/key.go per data-model.md `AppKey.app_id`, `AppKey.public_key`, `AppKey.fingerprint`, `AppKey.last_used_unix`
- [X] T008 [P] Create the `Installation` model in models/app/installation.go per data-model.md `Installation.app_id`, `Installation.account_id`, `Installation.repository_selection`, `Installation.permissions`, `Installation.events`, `Installation.installed_by_id`, `Installation.suspended_unix`, `Installation.suspended_by_id`, `Installation.tokens_issued`, with methods for the derived effective permissions, effective events and pending changes described there
- [X] T009 [P] Create the selected-repository model in models/app/installation_repo.go per data-model.md `Selected repository.installation_id`, `Selected repository.repo_id`
- [X] T010 [P] Create the installation-token model in models/app/token.go per data-model.md `Installation token.installation_id`, `Installation token.app_id`, `Installation token.token_hash`, `Installation token.token_salt`, `Installation token.token_last_eight`, `Installation token.permissions`, `Installation token.repo_ids`, `Installation token.expires_unix`
- [X] T011 [P] Create the manifest model in models/app/manifest.go per data-model.md `Manifest.id`, `Manifest.owner_name`, `Manifest.user_id`, `Manifest.manifest`, `Manifest.state`, `Manifest.logo_key`, `Manifest.logo_error`, `Manifest.app_id`, `Manifest.code_hash`, `Manifest.secrets_encrypted`, `Manifest.expires_unix`
- [X] T012 [P] Create the delivery model in models/app/delivery.go per data-model.md `Delivery.uuid`, `Delivery.app_id`, `Delivery.installation_id`, `Delivery.event_type`, `Delivery.payload_content`, `Delivery.is_delivered`, `Delivery.is_succeed`, `Delivery.delivered`, `Delivery.request_content`, `Delivery.response_content`
- [X] T013 [P] Create the app-request model in models/app/request.go per data-model.md `App request.app_id`, `App request.account_id`, `App request.repo_id`, `App request.requester_id`
- [X] T014 [P] Create the app-notice model in models/app/notice.go per data-model.md `App notice.kind`, `App notice.app_id`, `App notice.app_name`, `App notice.account_id`, `App notice.installation_id`, `App notice.details`
- [X] T015 [P] Create the attribution model in models/app/attribution.go per data-model.md `Attribution.type`, `Attribution.object_id`, `Attribution.repo_id`, `Attribution.commit_sha`, `Attribution.app_id`, `Attribution.app_slug`, `Attribution.app_name`
- [X] T016 [P] Add `NotificationSourceApp` and the nullable column from data-model.md "App notice (`app_notice`) and `notification.app_notice_id`" to the `Notification` struct in models/activities/notification.go
- [X] T017 Add migration 370 creating the ten tables and the `notification.app_notice_id` column exactly as defined in data-model.md "Entities" in modelmigration/v29/v370.go, register it in modelmigration/migrations.go, and add modelmigration/v29/v370_test.go (depends on T006–T016)
- [X] T018 [P] Add `CreateAppBotUser` (name `<slug>[bot]`, type bot, no password, no repository creation, synthesized no-reply address; the general username validator stays unchanged, D2) per data-model.md "Bot account" in models/user/user.go, with a unit test in models/user/user_test.go that an ordinary account cannot be created or renamed to a `…[bot]` name
- [X] T019 [P] Add the audit actions listed in data-model.md "Audit actions" to models/audit/action.go and to the scoped action sets in services/audit/scoped.go
- [X] T020 Add a `[apps] ENABLED` guard middleware returning 404 in services/context/app.go and reserve the guarded route groups for apps in routers/web/web.go and routers/api/v1/api.go (contracts/web-ui.md and contracts/rest-api.md: every app page and endpoint is 404 when disabled)

**Checkpoint**: Foundation ready — `make test-migration` and `go test ./models/app/` pass

---

## Phase 3: User Story 1 - Register an app and its keys (Priority: P1) 🎯 MVP

**Goal**: A user or organization owner registers an app, gets its bot account, App ID and client credentials, and manages signing keys

**Independent Test**: Register an app in settings, generate a key, and confirm the app, its bot account and the key fingerprint appear, and that the private key cannot be retrieved a second time

### Implementation for User Story 1

- [X] T021 [US1] Add app queries (by ID, slug, owner; count per owner; slug derivation per D3) to models/app/app.go and key queries (list, count, insert limited to two rows inside a transaction, delete) to models/app/key.go, honouring the rules under data-model.md "App (`app`)" and "AppKey (`app_key`)"; unit test the slug derivation in models/app/app_test.go
- [X] T022 [US1] Implement app registration in services/app/app.go: owner permission (user itself or organization owner, FR-004), `ALLOW_USER_APPS` and `MAX_APPS_PER_OWNER` checks, slug and bot-name collision check, one transaction creating the bot user (T018), a confidential `OAuth2Application` with the callback addresses (D7) and the `App` row with the webhook secret encrypted per data-model.md `App.webhook_secret_encrypted` (D9); record the `app:create` audit action without secrets (D19)
- [X] T023 [US1] Implement app update in services/app/app.go: name, homepage, description, callback addresses (at least one), webhook address / secret (write-only) / active, permissions and events validated per data-model.md `App.permissions` and `App.events`, visibility; record `app:update` with changed field names only
- [X] T024 [P] [US1] Implement key generation (RSA 2048 through `util.GenerateKeyPair`, private PEM returned once and never stored), listing and deletion in services/app/key.go per data-model.md `AppKey.public_key` and `AppKey.fingerprint`, and client-secret regeneration; record `app:key:add`, `app:key:remove`, `app:secret:regenerate`
- [X] T025 [US1] Implement app deletion in services/app/app.go following data-model.md "Deletion rules" row "App" (installations, selections, tokens, keys, deliveries, requests, OAuth2 application with grants and codes, pending manifests, then the bot user through normal non-purge deletion, D18); record `app:delete`
- [X] T026 [P] [US1] Add logo upload for an app (stored as the bot user's avatar, always 256×256) in services/app/logo.go, adding the always-resize variant of `ProcessAvatarImage` (D14, F16) in modules/avatar/avatar.go with a unit test in modules/avatar/avatar_test.go
- [X] T027 [P] [US1] Refuse, for app bot users (recognised through data-model.md `App.bot_user_id`), rename, type conversion, direct deletion and admin-created personal tokens in services/user/user.go, services/user/delete.go and routers/web/admin/users.go (D2, FR-003, US3-9)
- [X] T028 [P] [US1] Refuse app bot users as collaborators, team members and organization members in services/repository/collaboration.go, services/org/team.go and models/organization/org_user.go, and refuse SSH / GPG keys for them in services/asymkey (D2)
- [X] T029 [P] [US1] Hide app-owned OAuth2 applications from, and refuse edit / delete through, the OAuth2 application pages and API in routers/web/user/setting/oauth2_common.go and routers/api/v1/user/app.go (D7 consequence; contracts/rest-api.md "Changes to existing responses")
- [X] T030 [P] [US1] Refuse deleting a user or organization that owns apps (new `ErrUserOwnApps`; purge deletes the apps first) in services/user/delete.go and services/org/org.go (D18)
- [X] T031 [US1] Add owner-parameterised web handlers for list, new, edit, keys (+ delete, one-time private key download with `Cache-Control: no-store`), secret, delete and logo upload in routers/web/shared/app/apps.go, with forms in services/forms/app_form.go (routes in contracts/web-ui.md "Routes")
- [X] T032 [US1] Add thin wrappers in routers/web/user/setting/apps.go and routers/web/org/setting_apps.go and register the `…/settings/apps` routes behind the T020 guard in routers/web/web.go; the user list offers **New app** only when `ALLOW_USER_APPS` is on (US1-7)
- [X] T033 [P] [US1] Add templates templates/shared/app/list.tmpl, templates/shared/app/edit.tmpl (permissions per category, events, visibility, App ID, client ID, bot account) and templates/shared/app/keys.tmpl, the page shells templates/user/settings/apps.tmpl and templates/org/settings/apps.tmpl, and navbar entries in templates/user/settings/navbar.tmpl and templates/org/settings/navbar.tmpl, using fetch-action forms and `tw-*` utilities
- [X] T034 [US1] Add the English strings for app registration, keys, permission categories and events to options/locale/locale_en-US.json

### Tests for User Story 1

- [X] T035 [US1] Integration test `TestAppRegistration` covering US1-1 to US1-7 (bot account created, non-owner refused, key downloadable once, third key refused, per-owner limit, slug / bot-name collision, `ALLOW_USER_APPS` off) in tests/integration/app_registration_test.go

**Checkpoint**: An app with keys can be registered and managed from user and organization settings

---

## Phase 4: User Story 2 - Install an app and choose what it can reach (Priority: P1)

**Goal**: An account owner installs an app on all or selected repositories after seeing its permissions and events in plain language

**Independent Test**: Install a public app on an organization with a selection of repositories and confirm the installation lists exactly those repositories and the permissions that were shown

### Implementation for User Story 2

- [X] T036 [US2] Add installation queries (by ID, by app and account, by account, by app) to models/app/installation.go and selection queries to models/app/installation_repo.go, including the coverage condition as an SQL sub-query (never a materialized ID list, plan.md "Scale/Scope") per data-model.md "Selected repository (`app_installation_repo`)" and `Installation.repository_selection`
- [X] T037 [US2] Implement install in services/app/installation.go: only owners of the target account (FR-019), public app or the owner's own account for a private app (FR-016), one installation per data-model.md `Installation.app_id` (an existing one is returned, US2-6), approved values copied into data-model.md `Installation.permissions` and `Installation.events`, selected repositories validated per data-model.md `Selected repository.repo_id`; record `app_installation:create`
- [X] T038 [US2] Implement repository-selection change (all ↔ selected, add / remove) in services/app/installation.go, owners only; record `app_installation:repositories:update`
- [X] T039 [P] [US2] Add the `services/app` notifier removing a deleted or transferred repository from selections in services/app/notifier.go and register it in services/app/init.go (D18; data-model.md "Deletion rules" row "Repository")
- [X] T040 [P] [US2] Remove the installations of a deleted user or organization in services/user/delete.go and services/org/org.go (data-model.md "Deletion rules" row "Account with installations")
- [X] T041 [US2] Add the public app directory handler in routers/web/explore/app.go and the app page and install flow handlers (account choice limited to accounts the user owns, *All* / *Selected repositories*, confirm, redirect to the first callback address with `installation_id` and `setup_action=install`) in routers/web/app/app.go; register `/explore/apps`, `/-/apps/{slug}` and `/-/apps/{slug}/install` in routers/web/web.go (contracts/web-ui.md "Routes")
- [X] T042 [US2] Add installation list and detail handlers (permissions, events, repository selection) in routers/web/shared/app/installations.go with wrappers in routers/web/user/setting/installations.go and routers/web/org/setting_installations.go, registered in routers/web/web.go
- [X] T043 [P] [US2] Add templates templates/explore/apps.tmpl, templates/app/view.tmpl, templates/app/install.tmpl, templates/shared/app/permissions.tmpl (plain-language permission and event lines, FR-017), templates/shared/app/installation_list.tmpl and templates/shared/app/installation.tmpl, plus navbar entries in templates/explore/navbar.tmpl, templates/user/settings/navbar.tmpl and templates/org/settings/navbar.tmpl
- [X] T044 [P] [US2] Add the repository-selection control (search and pick repositories of the account) in web_src/js/features/app-install.ts and register it in web_src/js/index.ts, only as far as the template alone does not suffice (plan.md "Project Structure")
- [X] T045 [US2] Add the English strings for the directory, app page, install screen and installation pages to options/locale/locale_en-US.json

### Tests for User Story 2

- [X] T046 [US2] Integration test `TestAppInstallation` covering US2-1 to US2-6 and the edge cases "repository deleted or transferred" and "account with installations deleted" in tests/integration/app_installation_test.go
- [X] T047 [P] [US2] E2E test for the install screen (permissions shown, selected repositories, redirect) in tests/e2e/app-install.test.ts

**Checkpoint**: A registered app can be installed and its reach inspected and changed

---

## Phase 5: User Story 3 - The app authenticates and acts as its bot (Priority: P1)

**Goal**: The app proves its identity with a signed assertion, obtains installation tokens and uses them on the API, Git over HTTP, LFS and the package registry, limited to the installation's repositories and permissions

**Independent Test**: With a registered, installed app, obtain an installation token and confirm it can do what the installation allows on a covered repository, is refused everywhere else, and stops working after its lifetime

### Implementation for User Story 3

- [X] T048 [US3] Add the `ExtDoerData` kinds `app`, `app-installation-token` and `app-user` with the encodings of D4, an `IsAppDoer` helper, prefix dispatch in `GetDoerPermissionUser` and the derived scope in `GetDoerTokenScope` (D5 layer 1, never admin / user / all) in models/user/user_extdata.go and models/user/user_system.go, extending models/user/user_system_test.go
- [X] T049 [P] [US3] Implement assertion verification in services/app/assertion.go exactly per D8 and contracts/rest-api.md "Credentials" (app loaded by `iss`, only that app's keys from data-model.md `AppKey.app_id`, pinned RS256, `iat` / `exp` rules, app not suspended per data-model.md `App.suspended_unix`, feature enabled, one indistinguishable failure, `AppKey.last_used_unix` updated), with unit tests for US3-2 and US3-3 in services/app/assertion_test.go
- [X] T050 [US3] Add the app-assertion `auth.Method` in services/auth/app_assertion.go and place it before `OAuth2` in the API auth group in routers/api/v1/api.go (D8, F7)
- [X] T051 [P] [US3] Implement installation-token issuing, lookup and revocation in services/app/token.go: `gtis_` value stored per data-model.md `Installation token.token_hash`, `Installation token.token_salt` and `Installation token.token_last_eight`; narrowing validated per data-model.md `Installation token.permissions` and `Installation token.repo_ids` (whole request refused, FR-011); lifetime per data-model.md `Installation token.expires_unix`; refused for a suspended installation or app (FR-015); increments data-model.md `Installation.tokens_issued`; records `app_installation:token:issue` with installation, repository count and permissions only
- [X] T052 [US3] Accept installation tokens as Bearer / `token` credentials and as basic-auth password in services/auth/oauth2.go and services/auth/basic.go, rejecting them at authentication unless unexpired, installation and app not suspended and the feature enabled (D6); the doer is the bot user with `app-installation-token:<id>`
- [X] T053 [US3] Implement the default-deny route allow-list for app doers (the list in D5 layer 2 and contracts/rest-api.md "Credentials") in services/context/app_guard.go and install it right after authentication in routers/api/v1/api.go, routers/api/packages/api.go and the web auth middleware in routers/web/web.go
- [X] T054 [US3] Add the installation-token branch to `GetDoerRepoPermission` (state re-read from the database, per-unit modes = minimum of token, approved and app permissions through `ToUnitModes`, never admin; public read only when not covered, D6) and make `GetIndividualUserRepoPermission`, `IsUserRepoAdmin` and `CanDoerManageRepoDangerZone` return no access for app doers (D5 layer 3) in models/perm/access/repo_permission.go, with unit tests in models/perm/access/repo_permission_test.go
- [X] T055 [US3] Add dedicated commit-status and metadata checks to `Permission` in models/perm/access/repo_permission.go and use them in routers/api/v1/repo/status.go (D6 table, FR-048, FR-054)
- [X] T056 [P] [US3] Add "public, or covered by the credential" for app doers to `DoerTokenRepoCond` and `DoerTokenAllowsRepo` in models/repo/repo_list.go and switch the raw `Doer.IsAdmin` check in models/issues/issue_search.go to `DoerIsSiteAdminFullAccess` (D5 layer 4)
- [X] T057 [P] [US3] Apply the packages permission to app doers in services/context/package.go per D15 (all packages of the account with *All repositories*; only packages linked to a selected repository otherwise; unlinked publish refused)
- [X] T058 [P] [US3] Add the API types `App`, `Installation`, `InstallationToken`, `CreateInstallationTokenOption` and the list wrappers from contracts/rest-api.md in modules/structs/app.go, converters in services/convert/app.go, and swagger responses / options in routers/api/v1/swagger/app.go and routers/api/v1/swagger/options.go
- [X] T059 [US3] Implement `GET /app`, `GET /app/installations`, `GET /app/installations/{installation_id}` and `POST /app/installations/{installation_id}/access_tokens` (assertion only; another app's installation is 404) in routers/api/v1/app/app.go with the status codes of contracts/rest-api.md "App endpoints"
- [X] T060 [US3] Implement `GET /installation/repositories` and `DELETE /installation/token` (installation token only) in routers/api/v1/app/installation.go and `GET /apps/{slug}` in routers/api/v1/app/public.go; register all app routes behind the T020 guard in routers/api/v1/api.go and run `make generate-swagger`
- [X] T061 [P] [US3] Add a cron task deleting expired installation tokens in services/cron/tasks_basic.go backed by services/app/cleanup.go
- [X] T062 [US3] Make Git over HTTP and LFS honour the installation-token doer end to end (push requires *contents: write*; hooks rebuild the doer from the ext data string, F6) in routers/web/repo/githttp.go, services/lfs/server.go and modules/repository/env.go, changing code only where the new ext-data kind is not already carried

### Tests for User Story 3

- [X] T063 [P] [US3] Unit test classifying every registered API route for each app credential kind against the allow-list (new routes are denied by default, D22) in routers/api/v1/api_app_guard_test.go
- [X] T064 [US3] Integration test `TestAppInstallationTokenAPI` covering US3-1, US3-4, US3-5, US3-6, US3-7, US3-8 and US3-9 (SC-005) in tests/integration/app_token_test.go
- [X] T065 [P] [US3] Integration test `TestAppInstallationTokenGitLFSPackages` covering clone, refused and allowed push, LFS and package registry access with an installation token in tests/integration/app_token_git_test.go

**Checkpoint**: Quickstart scenarios 1 and 2 pass; an installed app works as a replacement for a machine user

---

## Phase 6: User Story 4 - Suspend or uninstall an app at once (Priority: P1)

**Goal**: An owner stops an app on their account with one click, effective on the next request

**Independent Test**: Issue a token, suspend the installation, and confirm the very next request with that token is refused and no further events are delivered for the account

### Implementation for User Story 4

- [X] T066 [US4] Implement suspend, unsuspend and uninstall in services/app/installation.go following the state transitions of data-model.md "Installation (`app_installation`)" (`Installation.suspended_unix`, `Installation.suspended_by_id`; uninstall removes selections and tokens), owners only (FR-019); record `app_installation:suspend`, `:unsuspend`, `:delete`
- [X] T067 [US4] Add **Suspend**, **Unsuspend** and **Uninstall** POST handlers in routers/web/shared/app/installations.go, routes in routers/web/web.go, the buttons and suspended state in templates/shared/app/installation.tmpl, and strings in options/locale/locale_en-US.json

### Tests for User Story 4

- [X] T068 [US4] Integration test `TestAppInstallationSuspend` covering US4-1, US4-3, US4-4 and US4-5 on the API and on `git fetch` (SC-003: refused on the next request, new token request 403) in tests/integration/app_suspend_test.go

**Checkpoint**: The P1 slice (US1–US4) is complete and shippable

---

## Phase 7: User Story 5 - One event stream for all installations (Priority: P2)

**Goal**: The app subscribes once and receives signed events for every covered repository, each naming its installation; the owner sees recent deliveries and can redeliver

**Independent Test**: Subscribe an app to push events, push to a covered and an uncovered repository, and confirm exactly one signed delivery arrives, for the covered one

### Implementation for User Story 5

- [X] T069 [US5] Expose from `services/webhook` a registration point called in `PrepareWebhooks` (services/webhook/webhook.go) and the shared "sign, send, record" routine extracted from services/webhook/deliver.go, without changing repository-webhook behaviour (D11, F13)
- [X] T070 [US5] Implement event selection in services/app/event.go: for a repository event pick installations per D11 and contracts/webhook-events.md "Subscribable events" (covered repository, nothing suspended, webhook active per data-model.md `App.webhook_active`, event in both data-model.md `App.events` and `Installation.events`, category readable in the effective permissions), add the `installation` member to the payload, and create one row per installation per data-model.md `Delivery.uuid` and `Delivery.installation_id`
- [X] T071 [US5] Implement sending, recording and redelivery (a new row copying payload and event) in services/app/delivery.go using the T069 routine with the headers of contracts/webhook-events.md "Request" and the secret from data-model.md `App.webhook_secret_encrypted`
- [X] T072 [US5] Send the lifecycle events `installation` (`created`, `deleted`, `suspend`, `unsuspend`) and `installation_repositories` (`added`, `removed`) from the install, selection, suspend, uninstall, account-deletion and repository-removal paths in services/app/installation.go and services/app/notifier.go, with payloads per contracts/webhook-events.md "Lifecycle events" (FR-037)
- [X] T073 [P] [US5] Add the `member` event type in modules/webhook/type.go, its payload in modules/structs/hook.go, collaborator added / removed / permission-changed methods in services/notify/notifier.go, services/notify/notify.go and services/notify/null.go, the calls in services/repository/collaboration.go, and delivery to apps only from services/app/notifier.go (D11 "member event")
- [X] T074 [US5] Add **Recent deliveries** and **Redeliver** handlers in routers/web/shared/app/deliveries.go, routes in routers/web/web.go, template templates/shared/app/deliveries.tmpl (request and response visible only to the app owner, FR-004) and strings in options/locale/locale_en-US.json
- [X] T075 [P] [US5] Extend the hook-task cleanup cron to `app_delivery` in services/cron/tasks_basic.go and services/app/cleanup.go (data-model.md "Delivery (`app_delivery`)")

### Tests for User Story 5

- [X] T076 [US5] Integration test `TestAppEvents` covering US5-1 to US5-5 and US4-2 against an `httptest` receiver (signature valid, `installation.id` present, nothing for an unselected repository, subscription refused without read permission, lifecycle events, failed delivery redelivered) in tests/integration/app_event_test.go

**Checkpoint**: Quickstart scenario 5 passes

---

## Phase 8: User Story 6 - The app acts on behalf of a signed-in user (Priority: P2)

**Goal**: A user authorizes the app through the standard flow; the app acts as that user, limited to what both the user and the installation may do, and the content shows a "via app" label

**Independent Test**: Authorize an app as a user with mixed access and confirm it can do, as that user, only what both the user and the installation are allowed to do

### Implementation for User Story 6

- [X] T077 [US6] Resolve OAuth2 access tokens whose grant belongs to an app-owned application to the user doer with `app-user:<grant id>` in services/auth/oauth2.go, refusing them when the app is suspended or the feature is off (D7)
- [X] T078 [P] [US6] Apply per-application lifetimes in `NewAccessTokenResponse` (access token `[apps] USER_TOKEN_LIFETIME`, refresh token 30 days) and ignore requested scopes for app clients in services/oauth2_provider/access_token.go (D7, FR-031)
- [X] T079 [P] [US6] Show the fixed consent wording "<App> wants to act on your behalf" for app clients in routers/web/auth/oauth2_provider.go and templates/user/auth/grant.tmpl, and list authorized apps with **Revoke** in templates/user/settings/applications.tmpl; strings in options/locale/locale_en-US.json
- [X] T080 [US6] Add the user-acting branch to `GetDoerRepoPermission` in models/perm/access/repo_permission.go: per unit the minimum of the user's own mode and the installation mode of D6 when a non-suspended installation covers the repository, otherwise public read only, never admin (D7, FR-029), with unit tests in models/perm/access/repo_permission_test.go
- [X] T081 [US6] Extend `DoerTokenRepoCond` / `DoerTokenAllowsRepo` in models/repo/repo_list.go and the package check in services/context/package.go for `app-user` doers (covered by the app **and** accessible to the user, D5 layer 4, D15)
- [X] T082 [US6] Implement `GET /user/installations` and `GET /user/installations/{installation_id}/repositories` in routers/api/v1/app/user.go, restrict `GET /user` to the basic profile for `app-user` doers in routers/api/v1/user/user.go, and register the routes in routers/api/v1/api.go (contracts/rest-api.md "User endpoints"); run `make generate-swagger`
- [X] T083 [US6] Write attributions from a notifier that reads the request's doer credential (new issue, pull request, comment, review, release, commits through the contents API) in services/app/attribution.go with queries in models/app/attribution.go per data-model.md `Attribution.type` and the uniqueness rule defined there (D16)
- [X] T084 [P] [US6] Add the optional `performed_via_app` member to `Issue`, `Comment`, `Release` and `PullReview` in modules/structs and fill it in services/convert (contracts/rest-api.md "Changes to existing responses")
- [X] T085 [US6] Batch-load attributions and render the **via <app>** label next to the author in templates/repo/issue/view_content.tmpl, templates/repo/issue/view_content/comments.tmpl, templates/repo/release/list.tmpl and templates/repo/commits_list.tmpl, loading them in the matching handlers under routers/web/repo

### Tests for User Story 6

- [X] T086 [US6] Integration test `TestAppUserToken` covering US6-1 to US6-7 and the edge case "authorization exists but the app is not installed" (SC-006; `expires_in` 28800, refresh, revoke, reduced access immediate, `GET /api/v1/user/emails` refused) in tests/integration/app_user_token_test.go

**Checkpoint**: Quickstart scenario 6 passes

---

## Phase 9: User Story 7 - Changing an app without widening access behind owners' backs (Priority: P2)

**Goal**: Increases to an app's permissions or events stay pending per installation until an owner accepts; reductions apply at once; owners are notified in-app and by e-mail

**Independent Test**: Raise an app's permissions and confirm an existing installation's tokens do not gain them until an owner of that installation accepts

### Implementation for User Story 7

- [X] T087 [US7] Implement permission-change handling in services/app/permission_change.go and call it from app update (T023): reductions and removed events are written down into every installation's data-model.md `Installation.permissions` and `Installation.events` in the same transaction, events whose category drops below read are removed, increases leave installations untouched (D10, FR-024, FR-026, FR-034)
- [X] T088 [US7] Implement **Accept** (approved values := the app's current values, owners only) in services/app/installation.go per the "accept changes" transition in data-model.md "Installation (`app_installation`)"; record `app_installation:permissions:accept` and send the `installation` / `new_permissions_accepted` lifecycle event when US5 is present
- [X] T089 [US7] Implement notices in services/app/notice.go: create a row per data-model.md `App notice.kind` and `App notice.details` and one notification per account owner with `NotificationSourceApp`, for permission or event changes and for app deletion (D13, FR-025)
- [X] T090 [US7] Make the notification list, counts, API conversion and templates tolerate and render app notices (`repo_id = 0`, D13 Review) in models/activities/notification.go, models/activities/notification_list.go, services/convert/notification.go, routers/web/user/notification.go and templates/user/notification/notification_div.tmpl
- [X] T091 [P] [US7] Add owner e-mails for permission changes and deleted apps in services/mailer/mail_app.go with templates templates/mail/app/permissions_changed.tmpl and templates/mail/app/app_deleted.tmpl and their `.devtest.yml` previews (plan.md "Project Structure")
- [X] T092 [US7] Mark pending lines **Updated** with an **Accept** action on the installation page: handler in routers/web/shared/app/installations.go, route in routers/web/web.go, template templates/shared/app/installation.tmpl, strings in options/locale/locale_en-US.json

### Tests for User Story 7

- [X] T093 [US7] Integration test `TestAppPermissionChange` covering US7-1 to US7-5 (pending until accepted, token unchanged before, reduction immediate for an existing token, notification and mail created, private app keeps installations but refuses new ones) in tests/integration/app_permission_change_test.go

**Checkpoint**: Quickstart scenario 4 passes

---

## Phase 10: User Story 8 - Create an app from a manifest in one step (Priority: P3)

**Goal**: A website submits a manifest; the user confirms on a Gitea page showing every value; the website exchanges a one-time code for the app's identifiers and secrets. Logos given by address are fetched safely by the instance

**Independent Test**: Submit a manifest, confirm, exchange the code, and verify the created app matches the manifest and the code cannot be used twice

### Implementation for User Story 8

- [X] T094 [P] [US8] Implement the logo fetch in services/app/logo.go exactly per D14 (http/https only, `egress.NewSecurityPolicy` transport so the policy applies to the connected address on every hop, five redirects, ten seconds, `[apps] LOGO_MAX_SIZE`, `CheckHostIPs` per hop behind a proxy, re-encode to 256×256 PNG) returning only the enumerated errors of contracts/web-ui.md "Logo address messages"
- [X] T095 [P] [US8] Unit tests for the logo fetch against `httptest` servers (redirect to a denied address makes no request there, six redirects, slow server, 404 `text/html`, non-image, oversized body, valid PNG; no response content in any error, SC-007) in services/app/logo_test.go
- [X] T096 [US8] Add the logo-address field to the app settings form (handler in routers/web/shared/app/apps.go, template templates/shared/app/edit.tmpl) showing the T094 message next to the field (FR-043, FR-046)
- [X] T097 [US8] Implement manifest parking, viewing (bind to the first signed-in viewer, organization owner check, validation with field-level problems and received values, one cached logo fetch) and confirmation (create app, first key and webhook secret; store secrets and code hash) in services/app/manifest.go with queries in models/app/manifest.go per data-model.md `Manifest.id`, `Manifest.manifest`, `Manifest.user_id`, `Manifest.logo_key`, `Manifest.logo_error`, `Manifest.code_hash`, `Manifest.secrets_encrypted` and `Manifest.expires_unix` (D12)
- [X] T098 [US8] Add the web handlers of contracts/web-ui.md "Manifest flow" in routers/web/app/manifest.go: submission accepted from any origin without consulting the session, confirmation page behind sign-in, confirm as a same-origin POST behind cross-origin protection, 303 to `redirect_url` with `code` and `state`; register the routes in routers/web/web.go so that only the submission route is exempt from cross-origin protection (FR-040)
- [X] T099 [P] [US8] Add the confirmation page templates/app/manifest_confirm.tmpl (every value as plain text, the redirect address and the notice that this site receives the app's credentials, problems next to fields, **Create app** disabled while problems exist, logo served from Gitea storage) and strings in options/locale/locale_en-US.json
- [X] T100 [US8] Implement `POST /app-manifests/{code}/conversions` in routers/api/v1/app/manifest.go (row deleted and secrets returned only if exactly one unexpired row was deleted, `Cache-Control: no-store`, identical 404 otherwise), its type in modules/structs/app.go, route in routers/api/v1/api.go; record `app:manifest:convert`; run `make generate-swagger`
- [X] T101 [P] [US8] Add a cron task deleting expired manifest rows and their temporary logo objects in services/cron/tasks_basic.go and services/app/cleanup.go

### Tests for User Story 8

- [X] T102 [US8] Integration test `TestAppManifest` covering US8-1, US8-2, US8-3 and US8-7, the anonymous-submission edge case and a cross-origin confirm being refused in tests/integration/app_manifest_test.go

**Checkpoint**: Quickstart scenario 7 passes

---

## Phase 11: User Story 9 - Repository admins see, request and allowlist apps (Priority: P3)

**Goal**: Repository admins see the installations covering their repository, request a public app, and add covering apps' bots to branch-protection allowlists

**Independent Test**: As repository admin, view the Apps tab, request an app, and add a covering app's bot to a push allowlist; confirm the bot can then push with a token that has *contents: write*

### Implementation for User Story 9

- [X] T103 [US9] Implement app requests in services/app/request.go with queries in models/app/request.go per data-model.md `App request.app_id` and `App request.requester_id` (public apps, or private apps owned by the same account; grants nothing; removed on install or app deletion), notifying owners through the `app_requested` notice of T089 and an e-mail in services/mailer/mail_app.go with templates/mail/app/app_requested.tmpl (FR-022)
- [X] T104 [US9] Add the repository **Apps** tab (installations covering this repository with their permissions, request form) in routers/web/repo/setting/apps.go, routes `/{owner}/{repo}/settings/apps` and `/request` in routers/web/web.go, template templates/repo/settings/apps.tmpl, navbar entry in templates/repo/settings/navbar.tmpl and strings in options/locale/locale_en-US.json
- [X] T105 [US9] Accept an app bot in `updateUserWhitelist` when an installation of its app covers the repository and refuse other app bots in models/git/protected_branch.go (D17, F22), with a unit test in models/git/protected_branch_test.go
- [X] T106 [US9] Offer the bots of covering installations for the push, merge and bypass lists in routers/web/repo/setting/protected_branch.go and templates/repo/settings/protected_branch.tmpl, and accept `<slug>[bot]` names with `422` for non-covering bots in routers/api/v1/repo/branch.go (contracts/rest-api.md "Changes to existing responses")

### Tests for User Story 9

- [X] T107 [US9] Integration test `TestAppRepoAdmin` covering US9-1 to US9-5 (tab lists only covering installations, request notifies and installs nothing, allowlisted bot pushes with *contents: write* and is refused after the repository leaves the selection, a posted status context is offered as a required check) in tests/integration/app_repo_admin_test.go

**Checkpoint**: Quickstart scenario 8 passes

---

## Phase 12: User Story 10 - Site administrator oversight (Priority: P3)

**Goal**: Site administrators list all apps, suspend one instance-wide, see statistics, and every lifecycle action is in the audit log

**Independent Test**: Suspend an app instance-wide and confirm it can no longer authenticate, use any token, or receive events anywhere

### Implementation for User Story 10

- [X] T108 [US10] Implement instance-wide suspend and unsuspend (data-model.md `App.suspended_unix`) in services/app/app.go, refusing new installations of a suspended app in services/app/installation.go; record `system:app:suspend` and `system:app:unsuspend`
- [X] T109 [US10] Add the admin page listing all apps with owner and installation count and the suspend / unsuspend actions in routers/web/admin/apps.go, routes `/-/admin/apps` in routers/web/web.go, template templates/admin/apps.tmpl, navbar entry in templates/admin/navbar.tmpl and strings in options/locale/locale_en-US.json
- [X] T110 [P] [US10] Add counts of apps, active installations, tokens issued (sum of data-model.md `Installation.tokens_issued`) and the delivery success rate to models/activities/statistic.go, modules/metrics/collector.go and the admin dashboard template templates/admin/dashboard.tmpl (FR-052)
- [X] T111 [P] [US10] Show app and installation actions in the user, organization and system audit log views by completing the scoped sets and message rendering in services/audit/scoped.go and services/audit/message.go (FR-051, SC-011)

### Tests for User Story 10

- [X] T112 [US10] Integration test `TestAppAdmin` covering US10-1 (assertion, installation token and user-acting token refused, no deliveries, no new installation), US10-2 (`[apps] ENABLED = false`: credentials refused, pages and endpoints 404) and US10-3 (each action of data-model.md "Audit actions" recorded with actor and no secret, key or token value) in tests/integration/app_admin_test.go

**Checkpoint**: All user stories are independently functional; quickstart scenarios 3 and 9 pass

---

## Phase 13: Polish & Cross-Cutting Concerns

**Purpose**: Checks and documentation that span stories

- [X] T113 Verify that a `<slug>[bot]` name is escaped wherever user names are put into paths — profile links, avatar-by-name routes and the mention parser — and fix the places found, starting from models/user/user.go `HomeLink` and modules/markup (D2 Review)
- [X] T114 [P] Add user documentation for the app developer workflow (register, key, assertion, installation token, events, acting for a user, manifest; delivery is attempted once, D11) in docs/apps.md, and confirm every endpoint of contracts/rest-api.md appears in templates/swagger/v1-swagger.generated.json after `make generate-swagger` (FR-053)
- [X] T115 [P] Review every log and audit call added under services/app, services/auth/app_assertion.go and routers/api/v1/app for secrets, keys, tokens or codes (FR-051, F19: the audit log does no redaction)
- [X] T116 Run `make fmt`, `make lint-go lint-js lint-css lint-templates`, `make generate-swagger && make swagger-validate` and `make test-migration`, fixing causes rather than disabling linters, per specs/001-gitea-apps/quickstart.md "Automated checks"
- [X] T117 Run the unit, integration and e2e commands and the nine manual scenarios of specs/001-gitea-apps/quickstart.md and fix what fails

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **User Stories (Phase 3–12)**: All depend on Foundational, and on each other as listed below
- **Polish (Phase 13)**: Depends on the stories being delivered

### User Story Dependencies

The feature is one chain of capabilities, so later stories build on earlier ones. Each remains independently *testable* once its prerequisites exist.

```text
Foundational
   └─ US1 register ─┬─ US2 install ── US3 tokens ─┬─ US4 suspend / uninstall      (P1 slice)
                    │                             ├─ US5 events
                    │                             ├─ US6 user-acting tokens
                    │                             └─ US9 repository admins (also needs US7 notices)
                    ├─ US7 permission changes (needs US2; token checks need US3)
                    ├─ US8 manifest and logo fetch (needs only US1)
                    └─ US10 admin oversight (needs US3; full test needs US5 and US6)
```

- **US1 (P1)**: after Foundational
- **US2 (P1)**: after US1
- **US3 (P1)**: after US2
- **US4 (P1)**: after US3
- **US5 (P2)**: after US3; its lifecycle events hook into US4's paths (T072)
- **US6 (P2)**: after US3 (shares `GetDoerRepoPermission`, the allow-list and the ext-data kinds)
- **US7 (P2)**: after US2 and US3; T088 sends its lifecycle event only when US5 is present
- **US8 (P3)**: after US1 only — can be built in parallel with US2–US7
- **US9 (P3)**: after US3 and US7 (T103 uses the notices of T089)
- **US10 (P3)**: after US3; T112 exercises user-acting tokens and deliveries, so run it after US5 and US6

### Within Each User Story

- Model queries before services, services before handlers, handlers before templates that need their data
- Tasks touching `routers/web/web.go`, `routers/api/v1/api.go`, `options/locale/locale_en-US.json`, `models/perm/access/repo_permission.go` or `services/app/installation.go` are sequential across stories (same files)
- Tests after the implementation tasks of the story; run `make fmt` and the matching `make lint-*` target after each task

### Parallel Opportunities

- Phase 2: T004–T016 are separate files; T018 and T019 are independent of them
- US1: T024, T026, T027, T028, T029, T030 and T033 alongside T022 / T023
- US3: T049, T051, T056, T057, T058 and T061 once T048 is done
- US8 as a whole alongside the P1 and P2 stories once US1 is done
- US5, US6 and US7 by different developers once US3 is done, coordinating on the shared files listed above

---

## Parallel Example: Foundational

```bash
# All model files at once:
Task: "Implement the PermissionSet value type in models/app/permission.go"
Task: "Implement the EventSet value type in models/app/event.go"
Task: "Create the App model in models/app/app.go"
Task: "Create the AppKey model in models/app/key.go"
Task: "Create the Installation model in models/app/installation.go"
Task: "Create the installation-token model in models/app/token.go"
```

## Parallel Example: User Story 1

```bash
Task: "Implement key generation, listing and deletion in services/app/key.go"
Task: "Add logo upload in services/app/logo.go and the always-resize variant in modules/avatar/avatar.go"
Task: "Refuse rename, type conversion, deletion and admin tokens for app bots in services/user"
Task: "Hide app-owned OAuth2 applications in routers/web/user/setting/oauth2_common.go and routers/api/v1/user/app.go"
Task: "Add templates under templates/shared/app/"
```

## Parallel Example: User Story 3

```bash
# After T048 (ext-data kinds):
Task: "Implement assertion verification in services/app/assertion.go"
Task: "Implement installation-token issuing in services/app/token.go"
Task: "Add app-doer conditions in models/repo/repo_list.go"
Task: "Apply the packages permission in services/context/package.go"
Task: "Add API types in modules/structs/app.go and converters in services/convert/app.go"
```

## Parallel Example: User Story 8

```bash
Task: "Implement the logo fetch in services/app/logo.go"
Task: "Add the confirmation page templates/app/manifest_confirm.tmpl"
Task: "Add the manifest cleanup cron task in services/cron/tasks_basic.go"
```

---

## Implementation Strategy

### MVP First

The smallest slice that is useful and safe to ship is the P1 group, not US1 alone: an app that can be registered but not installed, used or stopped delivers nothing.

1. Phase 1 and Phase 2
2. US1 → validate with T035 (registration works on its own and can be demonstrated)
3. US2 → US3 → US4, validating after each
4. **STOP and VALIDATE**: quickstart scenarios 1, 2 and 3 (owner suspension) — the replacement for machine users

### Incremental Delivery

1. P1 slice (US1–US4)
2. US5 events → quickstart 5
3. US6 acting for a user → quickstart 6
4. US7 permission changes → quickstart 4
5. US8 manifest and logo fetch → quickstart 7
6. US9 repository admins → quickstart 8
7. US10 admin oversight → quickstart 3 (instance-wide) and 9
8. Polish

US7 should ship no later than the release that opens apps to third-party installation. Before it lands, raising an app's permissions does not widen any installation (effective permissions are the minimum of the app's and the approved ones), but owners get no notice and have no way to accept the increase.

### Parallel Team Strategy

1. Everyone: Setup and Foundational
2. Developer A: US1 → US2 → US3 → US4
3. Developer B, once US1 is done: US8; then US7 after US3
4. Developer C, once US3 is done: US5, then US6
5. US9 and US10 last

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- Open points a maintainer should confirm before or during implementation are listed in plan.md "Open points for maintainer review" (D2, D9, D11, D12, D13, D15) and in spec.md "Assumptions"; tasks implement the decisions as written there
- Field constraints are defined only in data-model.md; tasks cite `Entity.field` instead of repeating them
- Tests create their own data; do not add fixtures unless a unit test cannot create the rows itself (D22)
- New `.go` files carry the current year in the copyright header; only `locale_en-US.json` is edited among locales (`AGENTS.md`)
- Commit after each task or logical group, using Conventional Commits
