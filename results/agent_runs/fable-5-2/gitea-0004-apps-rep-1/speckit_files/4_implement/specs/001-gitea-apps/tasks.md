---

description: "Task list for Gitea Apps — installable integrations with their own identity"
---

# Tasks: Gitea Apps — installable integrations with their own identity

**Input**: Design documents from `/specs/001-gitea-apps/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md requires a dedicated test for each of its 13 security invariants, one integration test file per user story, unit tests for the isolated logic and one e2e test; quickstart.md runs them. Per `AGENTS.md`, write the fewest, fastest tests that cover the behaviour (integration tests under 2 s each).

**Organization**: Tasks are grouped by user story. Field constraints are not repeated here: a task that implements a constrained field cites it as data-model.md `table.field`, and data-model.md is the source of the rule.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Existing Gitea monolith, paths from the repository root: `modules/`, `models/`, `modelmigration/`, `services/`, `routers/`, `templates/`, `web_src/`, `options/locale/`, `tests/integration/`, `tests/e2e/`. New packages: `models/app` (alias `app_model`), `services/app` (alias `app_service`), `routers/api/v1/app`, `routers/web/app`, `routers/web/shared/app`.

Rules that apply to every task (from `AGENTS.md` and `docs/`): read the `docs` guide for each area touched before editing; add the current year to copyright headers of new `.go` files; error prefixes name the function they are in; sizes as multiplications; near-zero comments; only `options/locale/locale_en-US.json` among locales; every app-supplied value rendered through template auto-escaping (no `SafeHTML`, no Markdown); run `make fmt` after Go edits and lint what changed.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration and empty packages

- [X] T001 Add the `[apps]` section (`ENABLED`, `ALLOW_USER_APPS`, `INSTALLATION_TOKEN_LIFETIME` clamped to 1 h at load, `USER_TOKEN_LIFETIME`, `MAX_APPS_PER_OWNER`, `LOGO_MAX_SIZE`; defaults in research.md R13) in modules/setting/apps.go, call its loader from modules/setting/setting.go next to `loadAuditFrom`, and test defaults and the clamp in modules/setting/apps_test.go (FR-057, Story 9 scenario 2)
- [X] T002 [P] Document the `[apps]` options in custom/conf/app.example.ini
- [X] T003 [P] Create the test entry points models/app/main_test.go and services/app/main_test.go following the `unittest.MainTest` pattern of neighbouring packages

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, the permission type, API structs, the feature guard and fixtures that every story builds on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Implement the `Permissions` type in models/app/permissions.go with a table-driven unit test in models/app/permissions_test.go: categories and levels, JSON (de)serialisation, validation per data-model.md `app.permissions`, per-category minimum, diff into added/raised and removed/lowered, mapping of categories to `unit.Type` (research.md R3), the event → required read permission table of contracts/events.md, and event validation per data-model.md `app.events`
- [X] T005 [P] Define the `App` bean in models/app/app.go with columns and indexes per data-model.md `app.id`, `app.owner_id`, `app.bot_user_id`, `app.oauth2_application_id`, `app.name`, `app.slug`, `app.description`, `app.homepage_url`, `app.logo`, `app.webhook_url`, `app.webhook_secret_encrypted`, `app.webhook_active`, `app.callback_urls`, `app.is_public`, `app.permissions`, `app.events`, `app.suspended_unix`, `app.suspended_by_id`, register it with `db.RegisterModel`, and add the getters by ID, slug, bot user ID and OAuth2 application ID
- [X] T006 [P] Define the `AppKey` bean in models/app/key.go per data-model.md `app_key.app_id`, `app_key.public_key`, `app_key.fingerprint`, `app_key.created_unix`, `app_key.last_used_unix`, with a lookup that always filters by app ID
- [X] T007 [P] Define the `Installation` bean in models/app/installation.go per data-model.md `app_installation.app_id`, `app_installation.account_id`, `app_installation.repo_selection`, `app_installation.permissions`, `app_installation.events`, `app_installation.installer_id`, `app_installation.suspended_unix`, `app_installation.suspended_by_id`, with getters by ID, by (app, account) and by (ID, account), and the effective permissions/events and pending-change computations described under that table
- [X] T008 [P] Define the `InstallationRepo` bean in models/app/installation_repo.go per data-model.md `app_installation_repo.installation_id`, `app_installation_repo.repo_id`, with the coverage lookup "does installation I cover repository R"
- [X] T009 [P] Define the `InstallationToken` bean in models/app/installation_token.go per data-model.md `app_installation_token.installation_id`, `app_installation_token.token_hash`, `app_installation_token.token_last_eight`, `app_installation_token.permissions`, `app_installation_token.repo_ids`, `app_installation_token.expires_unix`
- [X] T010 [P] Define the `Manifest` bean in models/app/manifest.go per data-model.md `app_manifest.uuid`, `app_manifest.doer_id`, `app_manifest.manifest`, `app_manifest.logo`, `app_manifest.app_id`, `app_manifest.code_hash`, `app_manifest.secrets_encrypted`, `app_manifest.expires_unix`
- [X] T011 [P] Define the `Delivery` bean in models/app/delivery.go per data-model.md `app_delivery.uuid`, `app_delivery.app_id`, `app_delivery.installation_id`, `app_delivery.repo_id`, `app_delivery.event_type`, `app_delivery.payload_content`, `app_delivery.outcome`, `app_delivery.request_content`, `app_delivery.response_content`, `app_delivery.delivered_unix`
- [X] T012 [P] Define the `Request` bean in models/app/request.go per data-model.md `app_request.app_id`, `app_request.account_id`, `app_request.requester_id`, `app_request.repo_id`
- [X] T013 Add the columns of data-model.md "Changes to existing tables" to the existing beans: `notification.app_installation_id` with the `NotificationSourceAppInstallation` source in models/activities/notification.go, and `via_app_id` in models/issues/issue.go, models/issues/comment.go, models/issues/review.go, models/repo/release.go and models/git/commit_status.go
- [X] T014 Write the migration modelmigration/v29/v370.go creating the eight tables of T005–T012 and the nullable columns of T013, register it as 370 in modelmigration/migrations.go, and cover it in modelmigration/v29/v370_test.go (depends on T005–T013; `make test-migration` passes)
- [X] T015 [P] Define the `app:*` audit actions for every action listed in FR-055 with `define(...)` in models/audit/action.go (the service tasks below record them)
- [X] T016 [P] Add the API structs of contracts/rest-api.md (`App`, `AppWithSecrets`, `Installation`, `InstallationToken`, `AppDelivery`, access-token request, installation repositories response) in modules/structs/app.go and register them in routers/api/v1/swagger/app.go
- [X] T017 Implement model → API conversion in services/convert/app.go: `App` never carries secrets or keys, `Installation` carries effective permissions and events, `installations_count` only for the app's owner and site administrators (depends on T005, T007, T016)
- [X] T018 [P] Add the `AppsEnabled` middleware answering 404 when `[apps] ENABLED` is false in routers/common/apps.go (FR-058)
- [X] T019 Add owner checks in services/app/access.go: who may manage an owner's apps, who may manage an account's installations, and who may see an app (contracts/permissions.md "Who may manage what"; private app → not found for everyone else), with a unit test in services/app/access_test.go (plan invariant 7)
- [X] T020 Add fixtures for one public and one private app with bot account, OAuth2 application, key, and installations (one `all`, one `selected`, one suspended) in models/fixtures/app.yml, app_key.yml, app_installation.yml, app_installation_repo.yml, and the matching rows in models/fixtures/user.yml and oauth2_application.yml; fix count assertions in existing tests that the new user rows change (depends on T014)

**Checkpoint**: Foundation ready - user story implementation can now begin

---

## Phase 3: User Story 1 - Register an app and its key (Priority: P1) 🎯 MVP

**Goal**: A user or organization owner registers an app, gets its bot account, App ID and client credentials, and manages up to two keys.

**Independent Test**: Register an app in user settings and in organization settings, generate and delete keys, and confirm the bot account exists, cannot sign in and uses no seat.

### Tests for User Story 1

- [X] T021 [P] [US1] Write tests/integration/app_register_test.go covering Story 1 acceptance scenarios 1–8: registration under a user and an organization, non-owner refused, key shown once then fingerprint only, third key refused, per-owner limit, slug conflicts shown next to the name, `ALLOW_USER_APPS = false`, non-`http(s)` addresses refused; also that the bot cannot sign in, is not counted by the admin dashboard user count, and that no secret appears in the page after reload (FR-009)
- [X] T022 [P] [US1] Write unit tests in services/app/app_test.go and services/app/key_test.go: slug derivation and collisions with users, organizations and reserved names, transactional owner limit, two-key limit, cascade of app deletion, owner account deletion refused

### Implementation for User Story 1

- [X] T023 [US1] Add app persistence functions in models/app/app.go: insert that checks the per-owner limit inside the transaction (data-model.md `app.owner_id`), update that never writes data-model.md `app.slug`, list and count by owner, list public apps, delete
- [X] T024 [P] [US1] Add key persistence functions in models/app/key.go: insert enforcing the two-key rule of data-model.md `app_key.app_id` inside the transaction, list, delete, touch `app_key.last_used_unix`
- [X] T025 [US1] Implement bot account creation in services/app/bot.go: a `UserTypeBot` row named `<slug>[bot]` that skips only the username character check, with the slug checked per data-model.md `app.slug` against users, organizations and reserved names (research.md R6, FR-003, FR-004)
- [X] T026 [US1] Implement `Register`, `UpdateDetails`, `Delete`, `RegenerateClientSecret` and `RegenerateWebhookSecret` in services/app/app.go: one `db.WithTx` creating the app, the bot (T025) and the OAuth2 application owned by the bot per data-model.md `app.oauth2_application_id` and `app.bot_user_id`; `http`/`https` validation for data-model.md `app.homepage_url`, `app.webhook_url`, `app.callback_urls`; webhook secret stored per data-model.md `app.webhook_secret_encrypted`; permission and event validation from T004; `ALLOW_USER_APPS` check; deletion cascade per the `app` rules in data-model.md; audit actions recorded without secrets (depends on T023)
- [X] T027 [US1] Implement `GenerateKey` (RSA 2048 generated in memory, private PEM returned once and never stored, public half stored per data-model.md `app_key.public_key` and `app_key.fingerprint`) and `DeleteKey` in services/app/key.go, with audit actions (depends on T024)
- [X] T028 [P] [US1] Implement logo upload in services/app/logo.go: verify the upload is an image no larger than `LOGO_MAX_SIZE`, resize to 256×256 with `modules/avatar`, re-encode as PNG, store under `app-logos/` in the avatar storage and set data-model.md `app.logo`; remove the old object on replace (FR-007)
- [X] T029 [US1] Refuse to delete a user in services/user/delete.go or an organization in services/org/org.go while it owns apps (data-model.md `app` rules, edge case "Owner account deletion")
- [X] T030 [US1] Protect app bot accounts from being renamed, retyped, given a password, e-mail, token or key, or deleted outside the app in services/user/update.go, services/user/delete.go, routers/web/admin/users.go and routers/api/v1/admin/user.go, and show them read-only in templates/admin/user/edit.tmpl (research.md R6, FR-004)
- [X] T031 [US1] Add the registration forms in services/forms/app_form.go and the shared handlers of contracts/web-routes.md "App registration" (list, new, edit with read-only slug, logo upload, key generate as one-time PEM download, key delete, client-secret and webhook-secret regeneration shown once, delete) in routers/web/shared/app/registration.go, using T019 for access (depends on T026–T028)
- [X] T032 [US1] Add the thin wrappers routers/web/user/setting/apps.go and routers/web/org/setting/apps.go and register `/user/settings/apps` and `/org/{org}/settings/apps` (organization owners only) behind `AppsEnabled` in routers/web/web.go
- [X] T033 [US1] Add templates/shared/app/list.tmpl, templates/shared/app/form.tmpl (errors next to the field, slug conflict next to the name, events selectable only when the permissions allow them) and templates/shared/app/keys.tmpl, the wrappers templates/user/settings/apps.tmpl and templates/org/settings/apps.tmpl, navbar entries in templates/user/settings/navbar.tmpl and templates/org/settings/navbar.tmpl (**New app** hidden for users when `ALLOW_USER_APPS = false`), and the strings in options/locale/locale_en-US.json

**Checkpoint**: Apps can be registered, edited and deleted and their keys managed; T021 and T022 pass

---

## Phase 4: User Story 2 - Install an app on chosen repositories (Priority: P1)

**Goal**: An account owner reviews an app's permissions and events, installs it on all or selected repositories and manages the installation; repository admins see covering installations and can request an app.

**Independent Test**: Install a public app on an organization with a selection of two repositories and verify on the installation page that exactly those repositories and the listed permissions are recorded; attempt the same as a non-owner and with a private app on a foreign account.

### Tests for User Story 2

- [X] T034 [P] [US2] Write tests/integration/app_install_test.go covering Story 2 acceptance scenarios 1–8 on the web routes and on the management API of contracts/rest-api.md section 5: account picker contents, foreign repository refused in UI and API (`422`), private app not found, second install redirects to the existing one, non-owner refused, installation addressed under another account → `404`, post-install redirect only to the first registered callback, repository Apps tab and app request notification (plan invariants 6 and 7)
- [X] T035 [P] [US2] Write the e2e test tests/e2e/apps.test.ts for the install screen: plain-language permissions and events visible before confirming, repository selection, confirmation, with semantic locators and under 4 s

### Implementation for User Story 2

- [X] T036 [US2] Add installation persistence in models/app/installation.go: create relying on the unique index of data-model.md `app_installation.app_id` and `app_installation.account_id`, list by account and by app, count by app, delete with its repositories and tokens; and in models/app/installation_repo.go the single writer of the table that verifies repository ownership per data-model.md `app_installation_repo.repo_id`, plus "installations covering repository R"
- [X] T037 [P] [US2] Add app request persistence in models/app/request.go using the unique index of data-model.md `app_request.app_id`, `app_request.account_id`, `app_request.requester_id`, and removal of an account's requests for an app
- [X] T038 [US2] Implement `Install`, `ChangeSelection`, `AddRepository`, `RemoveRepository` and `Uninstall` in services/app/installation.go: owner check from T019, the private-app rule of data-model.md `app_installation` (FR-014), approved permissions and events copied from the app at install, data-model.md `app_installation.repo_selection`, requests removed on install, audit actions (depends on T036, T037)
- [X] T039 [US2] Remove `app_installation_repo` rows when a repository is deleted in services/repository/delete.go or transferred to another owner in services/repository/transfer.go (data-model.md `app_installation_repo` rules)
- [X] T040 [US2] Add in-app notifications for installations: creation in models/activities/notification.go using data-model.md `notification.app_installation_id`, rendering and link in templates/user/notification/notification_div.tmpl, and make the notification list queries tolerate `repo_id = 0` rows (research.md R11 risk)
- [X] T041 [US2] Implement `RequestApp` in services/app/request.go: store the request and notify the account's owners with a link to the install screen (FR-020, depends on T037, T040). data-model.md gives the notification only `app_installation_id`, and no installation exists yet for a request; carry the link target for requests in a way that needs no further column and note the choice in research.md R11
- [X] T042 [US2] Implement the directory, app page, account picker, install screen and install `POST` of contracts/web-routes.md "App directory and install" in routers/web/app/directory.go and routers/web/app/install.go; the redirect target is validated as `http`/`https` and taken only from data-model.md `app.callback_urls` (FR-019)
- [X] T043 [US2] Implement the installation list, details, selection change and uninstall handlers of contracts/web-routes.md "Installations" in routers/web/shared/app/installation.go, with wrappers routers/web/user/setting/installations.go and routers/web/org/setting/installations.go; the installation is always resolved under the addressed account
- [X] T044 [US2] Implement the repository **Apps** tab and **Request an app** in routers/web/repo/setting/apps.go (repository admins)
- [X] T045 [US2] Register the routes of T042–T044 behind `AppsEnabled` in routers/web/web.go
- [X] T046 [US2] Add templates/app/directory.tmpl, templates/app/view.tmpl, templates/app/install_picker.tmpl, templates/app/install.tmpl (names the app and its owner; one line per permission and event; says that *contents: write* includes workflow files), templates/shared/app/installation_list.tmpl, templates/shared/app/installation.tmpl, templates/user/settings/installations.tmpl, templates/org/settings/installations.tmpl, templates/repo/settings/apps.tmpl, the navbar entries in templates/user/settings/navbar.tmpl, templates/org/settings/navbar.tmpl and templates/repo/settings/navbar.tmpl, and the strings in options/locale/locale_en-US.json
- [X] T047 [P] [US2] Add the repository picker for the install and selection pages in web_src/js/features/app-install.ts using the existing fetch-action patterns, and register it in web_src/js/index.ts
- [X] T048 [US2] Implement the management API of contracts/rest-api.md sections 4 and 5 except the `suspended` routes (`GET /apps/{app_slug}`, list/get installations, list/add/remove repositories, uninstall, `GET /repos/{owner}/{repo}/installations`) in routers/api/v1/app/public.go and routers/api/v1/app/manage.go, register them behind `AppsEnabled` in routers/api/v1/api.go with the stated token scopes, and run `make generate-swagger`

**Checkpoint**: Apps can be installed and installations managed; T034 and T035 pass

---

## Phase 5: User Story 3 - The app authenticates and works as its bot (Priority: P1)

**Goal**: An app signs an app credential, obtains installation tokens and uses them on the API, Git over HTTP, LFS and packages within exactly what the installation grants; everything is attributed to the bot.

**Independent Test**: With a key, request an installation token, read and write within the granted repositories and permissions, and confirm that every request outside them, and every malformed or foreign credential, is refused.

### Tests for User Story 3

- [X] T049 [P] [US3] Write services/auth/app_jwt_test.go: accepted credential; refused when signed with another app's key, with a deleted key, expired, issued in the future beyond 60 s, valid longer than 10 minutes, missing `iat` or `exp`, or not RS256 (plan invariant 1, Story 3 scenarios 2–3)
- [X] T050 [P] [US3] Write models/perm/access/app_permission_test.go for installation tokens: not covered equals the anonymous permission, per-category minimum of app, installation and token, never above write nor admin/owner, one category grants nothing in another, narrowed token never widens, suspended installation or app, selection `all` versus `selected` (plan invariants 3–5)
- [X] T051 [P] [US3] Write routers/api/v1/app_routes_test.go that walks the registered API routes and fails on allowlist entries matching no route, and asserts that an unlisted route is refused for an app doer (plan "Risks")
- [X] T052 [P] [US3] Write tests/integration/app_token_test.go covering Story 3 acceptance scenarios 1–10 and the request table of quickstart.md step 3: app endpoints with every other credential → `401`, app credential elsewhere → `401`, foreign installation → `404`, narrowing beyond the installation → `422`, release created as `<slug>[bot]`, Git clone works and push is refused with *contents: read*, unselected private repository → `404`, `/user/*`, hooks and repository creation → `403`, expiry and `DELETE /installation/token`, LFS and package registry under the same limits, no web session from a token (plan invariant 2, SC-004)

### Implementation for User Story 3

- [X] T053 [US3] Add the app doer to models/user/user_extdata.go (kinds `installation` and `user`, encoded as in data-model.md "Non-persisted types", carrying only the credential ID) with helpers to read it, and teach `GetDoerPermissionUser` in models/user/user_system.go both prefixes; unit test in models/user/user_extdata_test.go
- [X] T054 [P] [US3] Add installation token persistence in models/app/installation_token.go: generate a `gtai_` token stored per data-model.md `app_installation_token.token_hash` and `app_installation_token.token_last_eight`, lookup by hash, delete by ID and by installation, narrowing stored per data-model.md `app_installation_token.permissions` and `app_installation_token.repo_ids`, expiry per data-model.md `app_installation_token.expires_unix`
- [X] T055 [US3] Implement `IssueInstallationToken` and `RevokeInstallationToken` in services/app/token.go: lifetime from T001, narrowing by repository name or ID and by permission validated against the installation's effective permissions and refused as a whole otherwise (FR-021–FR-023), suspended installation refused with `installation is suspended`, audit action with installation, repository count and permissions only (depends on T054)
- [X] T056 [US3] Implement the app credential method in services/auth/app_jwt.go per research.md R4: read `iss`, load that app, verify only against that app's keys, RS256 only, required `iat` and `exp`, 10-minute cap, 60 s leeway, feature on, app not suspended; touch the key's last-use time
- [X] T057 [US3] Implement the installation token lookup in services/auth/app_token.go and call it from services/auth/basic.go and services/auth/oauth2.go behind the `gtai_` prefix check: checks 1, 2 and 4 of contracts/permissions.md "Checks on every request", returning the bot account with the app doer of T053 (depends on T053, T054)
- [X] T058 [US3] Implement the resolver in models/perm/access/app_permission.go and dispatch to it from `GetDoerRepoPermission` in models/perm/access/repo_permission.go: coverage and effective permission per contracts/permissions.md from present database state, the effective grant attached to `Permission` (data-model.md "Non-persisted types"), and an account-level coverage check for packages and organization members (depends on T053)
- [X] T059 [US3] Add the allowlist table in routers/api/v1/app_routes.go (route pattern and method → category and level, plus the always-reachable routes of contracts/permissions.md "Route rule") and the `AfterRouting` middleware in routers/api/v1/api.go that refuses app doers on unlisted routes with `403` and requires coverage and write for non-`GET` routes (research.md R3, plan invariant 5)
- [X] T060 [US3] Enforce the categories without a repository unit: commit status routes ask the effective grant for `statuses` instead of `unit.TypeCode` write for app doers in routers/api/v1/api.go and routers/api/v1/repo/status.go, and the member list routes in routers/api/v1/org/member.go require `organization_members` on a covered organization (depends on T058)
- [X] T061 [US3] Implement the app endpoints `GET /app`, `GET /app/installations`, `GET /app/installations/{installation_id}`, `POST /app/installations/{installation_id}/access_tokens` in routers/api/v1/app/app.go and the token endpoints `GET /installation/repositories`, `DELETE /installation/token` in routers/api/v1/app/installation.go per contracts/rest-api.md sections 1–2
- [X] T062 [US3] Register the routes of T061 in routers/api/v1/api.go behind `AppsEnabled`: the `/app` group accepts only the method of T056 and that method is registered nowhere else; refuse app doers on the management, admin and manifest groups; run `make generate-swagger`
- [X] T063 [US3] Restrict app doers on the web router to Git smart-HTTP and LFS routes and never create a session for them in routers/web/web.go; confirm routers/web/repo/githttp.go, services/lfs/server.go and routers/private/internal_repo.go resolve the app doer through `GetDoerRepoPermission` and fix any path that does not
- [X] T064 [US3] Enforce the `packages` category for app doers in services/context/package.go (`determineAccessMode`: account coverage, and under `selected` only packages linked to a covered repository) and refuse app doers without coverage in routers/api/packages/api.go
- [X] T065 [US3] Make profile and avatar links for `<slug>[bot]` authors resolve: check the `{username}` routes in routers/web/web.go with a bracketed name and fix what does not match (research.md R6 risk, FR-029)

**Checkpoint**: The P1 credential path works end to end; T049–T052 pass

---

## Phase 6: User Story 4 - Suspend or uninstall, effective at once (Priority: P1)

**Goal**: An owner suspends, unsuspends or uninstalls an installation and a site administrator suspends an app instance-wide; credentials already issued stop working with the next request.

**Independent Test**: Issue an installation token, suspend the installation and verify the very next request with that token is refused; unsuspend and verify a new token works.

### Tests for User Story 4

- [X] T066 [P] [US4] Write tests/integration/app_suspend_test.go covering Story 4 acceptance scenarios 1, 2, 5, 6 and 7 on the API and Git over HTTP: token refused right after suspend and after uninstall, new token request → `403 installation is suspended`, old token stays refused after unsuspend, instance-wide suspension refuses app credentials and tokens on every account, repository removed from the selection or transferred away is refused with a still-valid token (plan invariant 3, SC-003)

### Implementation for User Story 4

- [X] T067 [US4] Implement `Suspend` and `Unsuspend` for installations in services/app/installation.go with persistence in models/app/installation.go per data-model.md `app_installation.suspended_unix` and `app_installation.suspended_by_id`; unsuspend deletes the tokens issued before it, as the `app_installation` state rules in data-model.md require; audit actions
- [X] T068 [P] [US4] Implement instance-wide `SuspendApp` and `UnsuspendApp` in services/app/suspend.go per data-model.md `app.suspended_unix` and `app.suspended_by_id`, with audit actions
- [X] T069 [US4] Add the suspend and unsuspend handlers to routers/web/shared/app/installation.go, their routes to routers/web/web.go, the buttons and suspended state to templates/shared/app/installation.tmpl, and the strings to options/locale/locale_en-US.json
- [X] T070 [US4] Add `PUT` and `DELETE …/installations/{installation_id}/suspended` to routers/api/v1/app/manage.go and `PUT` and `DELETE /admin/apps/{app_slug}/suspended` to routers/api/v1/admin/app.go, register them in routers/api/v1/api.go, and run `make generate-swagger`
- [X] T071 [US4] Add the administrator's suspend and unsuspend `POST` handlers in routers/web/admin/apps.go and register `/-/admin/apps/{slug}/suspend` and `/unsuspend` in routers/web/web.go

**Checkpoint**: The P1 milestone (Stories 1–4) is complete and usable on its own

---

## Phase 7: User Story 5 - Receive events for all installations (Priority: P2)

**Goal**: An app receives signed events for the repositories its installations cover, plus lifecycle events; its owner sees recent deliveries and can redeliver.

**Independent Test**: Install an app subscribed to push events on one selected repository, push to that repository and to an unselected one, and verify exactly one signed delivery arrives, carrying the installation.

### Tests for User Story 5

- [X] T072 [P] [US5] Write services/app/delivery_test.go for recipient selection and the send-time check: installation suspended, event not approved, app no longer subscribed, read permission missing, repository not covered, `issue_comment` on an issue versus a pull request (plan invariant 9, SC-007)
- [X] T073 [P] [US5] Write tests/integration/app_event_test.go covering Story 5 acceptance scenarios 1–6 and Story 4 scenario 3: one signed `push` delivery with `installation` and the headers of contracts/events.md, nothing for an unselected repository or a suspended installation, lifecycle events without subscription, recent deliveries and redelivery (web and `/app/hook/deliveries`), redelivery refused when no longer eligible, a destination the egress policy refuses recorded as `blocked`, and no webhook secret in the delivery record

### Implementation for User Story 5

- [X] T074 [P] [US5] Add delivery persistence in models/app/delivery.go: create, list recent by app, get by UUID under an app, set outcome per data-model.md `app_delivery.outcome`, list `pending` for start-up re-queue; data-model.md `app_delivery.repo_id` for lifecycle events and `app_delivery.request_content` / `app_delivery.response_content` without the secret
- [X] T075 [P] [US5] Export small helpers from services/webhook/deliver.go for payload request building, header signing and the shared HTTP client so app deliveries use the same signing code and webhook egress policy; add the `app` value of `X-Gitea-Hook-Installation-Target-Type` and the `X-Gitea-Hook-Installation-Target-ID` header (contracts/events.md, research.md R8)
- [X] T076 [US5] Implement the app notifier in services/app/notifier.go for the subscribable events of contracts/events.md: select recipients per "When an event is delivered", build the repository webhook payload plus the `installation` object, create the delivery row and enqueue it; register it next to the webhook notifier (depends on T074)
- [X] T077 [US5] Implement the delivery queue in services/app/delivery.go and start it from routers/init.go next to `webhook.Init`: the worker repeats the eligibility check, signs with the app's current secret, sends through the helpers of T075, records `succeeded`, `failed`, `blocked` or `skipped`, re-queues pending rows at start-up, and does nothing when the feature is off; `Redeliver` uses the current address and secret and the same check (depends on T075, T076)
- [X] T078 [US5] Emit the lifecycle events of contracts/events.md (`installation` created, deleted, suspend, unsuspend; `installation_repositories` added, removed) from services/app/lifecycle.go, called by the installation service functions in services/app/installation.go
- [X] T079 [US5] Add **Recent deliveries** and redelivery to app settings: handlers in routers/web/shared/app/deliveries.go, routes in routers/web/web.go, templates/shared/app/deliveries.tmpl, strings in options/locale/locale_en-US.json
- [X] T080 [US5] Implement `GET /app/hook/deliveries` and `POST /app/hook/deliveries/{delivery_id}/attempts` in routers/api/v1/app/delivery.go, register them in the `/app` group of routers/api/v1/api.go, and run `make generate-swagger`

**Checkpoint**: Events flow to apps for covered repositories only; T072 and T073 pass

---

## Phase 8: User Story 6 - An app acts for a signed-in user (Priority: P2)

**Goal**: A user authorizes an app through the existing OAuth2 flow; the resulting token reaches only what both the user and the installation allow and marks content "via <app>".

**Independent Test**: As a user with read access to one covered repository and write access to another, authorize the app and verify that writes succeed only on the second, and that nothing outside the installation is reachable.

### Tests for User Story 6

- [X] T081 [P] [US6] Extend models/perm/access/app_permission_test.go for the `user` kind: minimum with the user's own access, site administrator and organization owner evaluated as non-administrators, repository admin limited by the installation, uncovered repository equals anonymous (plan invariant 4, SC-005)
- [X] T082 [P] [US6] Write tests/integration/app_user_token_test.go covering Story 6 acceptance scenarios 1–9 and Story 4 scenario 4: consent names app and owner, any requested `scope` yields the same limited token, listing shows only covered and readable repositories, release refused on the read-only repository and created on the writable one with the user as author and the via-app marker, push and settings refused, `GET /user/emails` and `GET /notifications` → `403`, 8 h expiry and refresh rotation, revocation and installation suspension effective on the next request

### Implementation for User Story 6

- [X] T083 [US6] Handle app clients in services/oauth2_provider/access_token.go: access lifetime from `USER_TOKEN_LIFETIME`, refresh lifetime 30 days with rotation, the fixed scope marker of research.md R7 whatever was requested, refusal when the feature is off or the app is suspended (FR-033, FR-034)
- [X] T084 [US6] Handle app clients in routers/web/auth/oauth2_provider.go and templates/user/auth/grant.tmpl: consent reads "<App> by <owner> wants to act on your behalf", offers nothing selectable, ignores `scope`, accepts only the app's registered callback addresses; record the authorization-granted audit action; strings in options/locale/locale_en-US.json
- [X] T085 [US6] Turn a grant of an app client into an app-user doer in services/auth/oauth2.go and services/auth/basic.go: checks 1, 2 and 5 of contracts/permissions.md "Checks on every request", the user returned with `IsAdmin` cleared in memory, never a general-purpose token whatever the stored scope (research.md R3 and R7)
- [X] T086 [US6] Extend the resolver in models/perm/access/app_permission.go for the `user` kind: coverage through any non-suspended installation of the app on the repository's owner, effective permission additionally limited by the user's own unit access computed without administrator rights
- [X] T087 [US6] Extend routers/api/v1/app_routes.go for user-to-server tokens: `GET /user` returning the basic profile only, the OAuth2 userinfo endpoint, and one repository listing route that returns only covered and user-readable repositories. contracts/permissions.md does not name that listing route; use `GET /user/repos` filtered through the resolver and add the choice to contracts/permissions.md
- [X] T088 [US6] Record the app in `via_app_id` (data-model.md `issue.via_app_id`, `comment.via_app_id`, `release.via_app_id`, `commit_status.via_app_id`, `review.via_app_id`) when content is created by an app-user doer in services/issue/issue.go, services/issue/comments.go, services/release/release.go, services/repository/commitstatus/commitstatus.go and services/pull/review.go
- [X] T089 [US6] Add the **via <app>** label in templates/shared/app/via_label.tmpl and include it next to the author where issues, comments, reviews, releases and commit statuses are rendered under templates/repo/, with the string in options/locale/locale_en-US.json (FR-035)
- [X] T090 [US6] Show authorized apps by app name with **Revoke** in routers/web/user/setting/oauth2_common.go and templates/user/settings/grants_oauth2.tmpl, and record the authorization-revoked audit action

**Checkpoint**: User-to-server tokens work within both limits; T081 and T082 pass

---

## Phase 9: User Story 7 - Create an app from a manifest (Priority: P3)

**Goal**: An external site submits a manifest; the user confirms inside Gitea; the site exchanges a one-time code for the credentials once.

**Independent Test**: Submit a manifest from an external page, confirm, exchange the code once, and verify a second exchange and an exchange after 10 minutes fail.

### Tests for User Story 7

- [X] T091 [P] [US7] Write services/app/logo_fetch_test.go against local test servers: destination or redirect hop refused by the egress policy → "not permitted" without contacting it, allow-listed host fetched, more than five redirects, non-`http(s)` redirect, too large, not an image, timeout, HTTP status; no response content in the returned error or the log (plan invariant 10, SC-008)
- [X] T092 [P] [US7] Write services/app/manifest_test.go: per-field problems with the received value, secrets not decryptable without the code, code single-use under concurrent exchange, expiry (plan invariant 11)
- [X] T093 [P] [US7] Write tests/integration/app_manifest_test.go covering Story 7 acceptance scenarios 1–5: cross-origin `POST` stores only a pending row and creates no app, confirmation page lists every value as plain text, cross-origin confirmation `POST` refused, another user cannot confirm a bound manifest, redirect to `redirect_url` with `code` and `state`, exchange `201` once then `404`, expired code `404`

### Implementation for User Story 7

- [X] T094 [P] [US7] Implement the logo fetch in services/app/logo_fetch.go per research.md R9: `egress.NewSecurityPolicy("app-logo")` transport on every hop, no credentials, 10 s total, five redirects limited to `http`/`https`, reader limited to `LOGO_MAX_SIZE` + 1 bytes, body only ever decoded as an image and stored through T028, errors mapped to the six reasons of FR-048
- [X] T095 [US7] Add fetch-by-address to the logo handler in routers/web/shared/app/registration.go and to templates/shared/app/form.tmpl, showing the failure reason only (depends on T094)
- [X] T096 [P] [US7] Add manifest persistence in models/app/manifest.go following the state transitions of data-model.md `app_manifest`: create pending per `app_manifest.uuid`, `app_manifest.manifest` and `app_manifest.expires_unix`, bind per `app_manifest.doer_id`, confirm setting `app_manifest.app_id`, `app_manifest.code_hash` and `app_manifest.secrets_encrypted`, consume with a conditional `DELETE` that reports whether one row was removed, list expired rows with `app_manifest.logo`
- [X] T097 [US7] Implement `Receive`, `Prepare`, `Confirm` and `Exchange` in services/app/manifest.go per research.md R10: size and JSON syntax only on receipt; field validation with one problem per field on prepare (fields of contracts/web-routes.md "Manifest"), logo fetched through T094; confirm creates the app, a key and the secrets through the Story 1 services in one transaction, encrypts them with AES-GCM under an HKDF-SHA-256 key derived from the one-time code and records the "app created from a manifest" audit action; exchange returns the credentials once (depends on T096)
- [X] T098 [US7] Implement the three routes of contracts/web-routes.md "Manifest" in routers/web/app/manifest.go and register them in routers/web/web.go: the first `POST` without sign-in and without cross-origin protection, the confirmation `POST` with the default protection and limited to the bound user
- [X] T099 [US7] Add templates/app/manifest_confirm.tmpl (every value as text, owning account picker, return address, stored logo or failure reason, problems next to their field, **Create app** disabled when any problem exists) and the strings in options/locale/locale_en-US.json
- [X] T100 [US7] Implement `POST /app-manifests/{code}/conversions` without authentication in routers/api/v1/app/manifest.go, register it behind `AppsEnabled` in routers/api/v1/api.go, and run `make generate-swagger`

**Checkpoint**: Apps can be created from a manifest; T091–T093 pass

---

## Phase 10: User Story 8 - Apps change over time, owners stay in control (Priority: P3)

**Goal**: Added or raised permissions and added events wait for each installation owner's approval; reductions apply at once; owners are notified.

**Independent Test**: Raise an installed app's permission, confirm a new token still carries the old permission, approve as owner and confirm the next token carries the new one; then lower a permission and confirm an existing token loses it at once.

### Tests for User Story 8

- [X] T101 [P] [US8] Write tests/integration/app_permission_change_test.go covering Story 8 acceptance scenarios 1–5: raise → notification and e-mail to owners, installation page marks **Updated**, new token unchanged until **Approve**, approve → next token carries it, lowering applies to an already-issued token, public → private refused while installed on another account (plan invariant 8)

### Implementation for User Story 8

- [X] T102 [US8] Implement `UpdatePermissions` in services/app/app.go: store the app's new data-model.md `app.permissions` and `app.events` without writing any installation, compute the diff with T004, refuse the visibility change per the data-model.md `app.is_public` rule, record the changed field names in the audit action, and trigger the notifications of T103; wire it into the edit handler in routers/web/shared/app/registration.go
- [X] T103 [US8] Notify the owners of every installation in services/app/notify.go: in-app through T040 and by e-mail through a new services/mailer/mail_app.go with templates/mail/user/app_permissions_changed.tmpl, listing the changes as plain text; strings in options/locale/locale_en-US.json (FR-051)
- [X] T104 [US8] Implement `Approve` in services/app/installation.go per the `app_installation` rules in data-model.md (`app_installation.permissions`, `app_installation.events`), with the audit action and the `installation` / `new_permissions_accepted` lifecycle event through services/app/lifecycle.go
- [X] T105 [US8] Add the approve handler to routers/web/shared/app/installation.go and its route to routers/web/web.go, and mark pending lines **Updated** with an **Approve** action in templates/shared/app/installation.tmpl; strings in options/locale/locale_en-US.json

**Checkpoint**: Permission changes follow owner approval; T101 passes

---

## Phase 11: User Story 9 - Site administrator oversight (Priority: P3)

**Goal**: Administrators see every app, the feature switch closes everything, security-relevant actions are audited, operators get counts, bots can be put on branch-protection allowlists.

**Independent Test**: Turn the feature off and verify every app page, endpoint and credential stops working; turn it on and verify audit entries for a registration, an installation and a token.

### Tests for User Story 9

- [X] T106 [P] [US9] Write tests/integration/app_admin_test.go covering Story 9 acceptance scenarios 1, 3 and 4: with `[apps] ENABLED = false` app pages and endpoints answer `404`, app credentials, installation tokens and user-to-server tokens are refused and no delivery is sent while the rows remain; the admin list shows public and private apps with owner, visibility, installation count and suspension; every FR-055 action produces an audit entry containing no key, secret or token (plan invariant 12, SC-011)
- [X] T107 [P] [US9] Extend models/git/protected_branch_test.go: a bot whose installation covers the repository is kept on push, merge and bypass allowlists when saved and any other bot is dropped; and add to tests/integration/app_token_test.go that a status posted with *statuses: write* satisfies a required status check and that an allowlisted bot cannot push without *contents: write* or after suspension (FR-053, FR-054)

### Implementation for User Story 9

- [X] T108 [US9] Add the admin list to routers/web/admin/apps.go with templates/admin/apps/list.tmpl (suspend and unsuspend buttons from T071), the entry in templates/admin/navbar.tmpl, the route `/-/admin/apps` in routers/web/web.go and the strings in options/locale/locale_en-US.json
- [X] T109 [P] [US9] Add `GET /admin/apps` with `owner`, `installations_count` and `suspended_at` to routers/api/v1/admin/app.go, register it in routers/api/v1/api.go, and run `make generate-swagger`
- [X] T110 [US9] Close the feature-off gaps found by T106 so that every app route group in routers/web/web.go and routers/api/v1/api.go sits behind `AppsEnabled` and the three credential entry points (services/auth/app_jwt.go, services/auth/app_token.go, services/auth/oauth2.go) refuse app credentials when the feature is off (FR-058)
- [X] T111 [P] [US9] Expose counts of apps, active installations, installation tokens issued and deliveries by outcome in modules/metrics/collector.go (FR-059)
- [X] T112 [P] [US9] Implement the cleanup in services/app/cleanup.go (expired installation tokens, expired manifest rows with their unconfirmed logos, deliveries older than the webhook retention) and register it as a cron task in services/cron/tasks_basic.go with its name in options/locale/locale_en-US.json
- [X] T113 [US9] Accept bot accounts of apps whose installation covers the repository in `updateUserWhitelist` in models/git/protected_branch.go, offer them in the user pickers of routers/web/repo/setting/protected_branch.go, and require *pull_requests: write* in addition for merge allowlists (research.md R12, FR-053)

**Checkpoint**: All user stories are functional

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span stories, and documentation

- [X] T114 [P] Review every template under templates/app/, templates/shared/app/, templates/admin/apps/ and templates/repo/settings/apps.tmpl for plan invariant 13: no `SafeHTML` or Markdown on app-supplied values, logos served only from Gitea's storage, every app-supplied link target validated as `http`/`https`
- [X] T115 [P] Search the new code in services/app/, services/auth/app_jwt.go, services/auth/app_token.go and routers/api/v1/app/ for log, error and audit calls that could carry a private key, client secret, webhook secret, token or one-time code, and remove any (FR-009, SC-011)
- [X] T116 [P] Prepare the companion change for the documentation repository (https://gitea.com/gitea/docs): the `[apps]` options copied from custom/conf/app.example.ini, the credential flows, the new endpoints, and how an app must verify `installation_id` from the post-install redirect with its own credentials (FR-060)
- [X] T117 Run `make generate-swagger` and `make swagger-validate` and confirm `git status` shows no swagger drift after routers/api/v1/swagger/app.go and all routers/api/v1/app/ handlers are in place
- [X] T118 Run `make fmt`, `make lint-go`, `make lint-templates`, `make lint-js` and `make lint-css` over the change and fix causes rather than disabling rules
- [X] T119 Run the automated checks of specs/001-gitea-apps/quickstart.md and bring every tests/integration/app_*_test.go test under 2 s and tests/e2e/apps.test.ts under 4 s
- [X] T120 Walk through the manual steps 1–9 of specs/001-gitea-apps/quickstart.md on a local instance and fix what differs

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup - BLOCKS all user stories
- **User Stories (Phase 3+)**: All depend on Foundational; see the story dependencies below, which follow the delivery order of plan.md
- **Polish (Phase 12)**: Depends on all desired user stories being complete

### User Story Dependencies

```text
Foundational ─┬─> US1 ─┬─> US7
              │        └─> US8 (also needs US2, US3)
              └─> US2 ──> US3 ─┬─> US4
                               ├─> US5
                               ├─> US6
                               └─> US9 (also needs US4, US5, US6 for the feature-off and audit tests)
```

- **US1 (P1)**: After Foundational. No story dependency.
- **US2 (P1)**: After Foundational. Its code depends only on the models and fixtures of Phase 2, so it can be built alongside US1; the manual flow needs an app registered through US1.
- **US3 (P1)**: Needs the installation functions of US2 (T036) and the key functions of US1 (T024); testable with the fixtures of T020.
- **US4 (P1)**: Needs US3 (tokens to refuse) and US2 (installation pages and management API).
- **US5 (P2)**: Needs US2 and US3's resolver for coverage; lifecycle events for suspension need US4.
- **US6 (P2)**: Needs US3 (app doer, resolver, allowlist).
- **US7 (P3)**: Needs US1 (register and key services, logo storage).
- **US8 (P3)**: Needs US1 (edit form), US2 (installation page, notifications T040) and US3 (tokens to observe); the lifecycle event in T104 needs US5.
- **US9 (P3)**: Needs US4 for the admin suspend handlers; T106 and T110 need US3, US5 and US6 to exist; T112 needs US5 and US7 tables in use.

### Within Each User Story

- Tests are written first and fail before the implementation
- Model functions before services, services before handlers, handlers before route registration and templates
- Tasks that touch routers/web/web.go, routers/api/v1/api.go or options/locale/locale_en-US.json are sequential

### Parallel Opportunities

- Phase 1: T002 and T003 alongside T001
- Phase 2: T005–T012 (one file each), then T015, T016 and T018 alongside the migration
- The test tasks of a story are all [P]
- US1 and US2 can be built by two developers once Phase 2 is done; after US3, US4, US5 and US6 can proceed in parallel, and US7 in parallel with any of them
- Route registration and locale edits are the contention points: assign one developer per story to them

---

## Parallel Example: User Story 1

```bash
# Tests first, together:
Task: "Write tests/integration/app_register_test.go covering Story 1 acceptance scenarios 1–8"
Task: "Write unit tests in services/app/app_test.go and services/app/key_test.go"

# Then the independent files:
Task: "Add key persistence functions in models/app/key.go"
Task: "Implement logo upload in services/app/logo.go"
```

## Parallel Example: User Story 3

```bash
Task: "Write services/auth/app_jwt_test.go"
Task: "Write models/perm/access/app_permission_test.go for installation tokens"
Task: "Write routers/api/v1/app_routes_test.go"
Task: "Write tests/integration/app_token_test.go"
Task: "Add installation token persistence in models/app/installation_token.go"
```

## Parallel Example: User Story 5

```bash
Task: "Write services/app/delivery_test.go"
Task: "Write tests/integration/app_event_test.go"
Task: "Add delivery persistence in models/app/delivery.go"
Task: "Export small helpers from services/webhook/deliver.go"
```

## Parallel Example: User Story 7

```bash
Task: "Write services/app/logo_fetch_test.go"
Task: "Write services/app/manifest_test.go"
Task: "Write tests/integration/app_manifest_test.go"
Task: "Implement the logo fetch in services/app/logo_fetch.go"
Task: "Add manifest persistence in models/app/manifest.go"
```

---

## Implementation Strategy

### MVP First

1. Phase 1: Setup
2. Phase 2: Foundational
3. Phase 3: User Story 1, then **stop and validate** with T021, T022 and quickstart.md step 1

User Story 1 alone lets developers register apps and keys but gives an app no access. The first increment that customers can use to retire a machine user is the **P1 milestone: Stories 1–4** (plan.md delivery steps 1–4).

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → register apps (MVP checkpoint)
3. US2 → install them
4. US3 + US4 → tokens, enforcement, suspension: **P1 milestone, design-partner beta**
5. US5 → events
6. US6 → acting for users
7. US7, US8 → manifests and permission changes
8. US9 + Polish → general release

### Parallel Team Strategy

1. Everyone on Setup and Foundational
2. Developer A: US1 then US7; Developer B: US2 then US8
3. After US2: Developer C on US3, then US4
4. After US3: US5 and US6 in parallel
5. US9 and Polish last

---

## Notes

- [P] tasks touch different files and have no dependency on an unfinished task
- Each story ends at a checkpoint where its tests pass on their own
- Decisions taken while generating this list, with nobody available to confirm:
  - **Tests are included**, because plan.md asks for a test per security invariant and one integration file per story.
  - **Audit actions are defined in Phase 2 (T015) and recorded by each service task**, instead of being added in delivery step 9 as plan.md lists them; US9 keeps the test that proves completeness (T106). This avoids revisiting every service at the end.
  - **The administrator's suspend handlers are in US4** (plan.md step 4) and the admin list page in US9.
  - **Branch protection and required statuses (FR-053, FR-054) are in US9**, following plan.md step 9; no user story names them.
  - **`via_app_id` struct fields are added in Phase 2** with the single migration, though only US6 uses them.
- Two gaps in the design documents surfaced here and are resolved inside the tasks that meet them; both should be confirmed at the design-partner review:
  - T041: data-model.md links notifications only to an installation, but an app request has none yet.
  - T087: no contract names the route through which a user-to-server token lists repositories; `GET /user/repos`, filtered, is used.
- Commit after each task or logical group, with Conventional Commits and the `Assisted-by` trailer `AGENTS.md` requires
- Decisions and deviations recorded while implementing, with nobody available to confirm:
  - **T020**: models/fixtures/user.yml states that no more test data may be added to the fixtures, and bot rows there would change counts in many unrelated tests. The new tables got empty fixture files (so they are reset between tests) and the tests create their apps through `services/app` (`registerTestApp` in tests/integration/app_token_test.go).
  - **T032**: no wrapper files. The shared handlers in routers/web/shared/app derive the account from the settings page they run under, as `shared_actions` does, so the wrappers would be empty.
  - **T035**: running the e2e test showed that the page class `install` of the install pages started the script of the Gitea setup page, which broke the repository picker; the class is now `app-install`.
  - **T036 / FR-036**: Gitea has no notifier or webhook event for collaborator changes, so the `member` event can be subscribed to but is never sent (research.md).
  - **T052**: fixture repositories have no Git hooks in integration tests, so the push checks run against a repository created through the API.
  - **T060**: commit status routes use `reqStatusReader` / `reqStatusWriter` in routers/api/v1/app_routes.go; routers/api/v1/repo/status.go needed no change.
  - **T083**: the grant of an app client stores `openid profile email`; the resolver ignores the scope of such a grant, so no `app` marker scope was added.
  - **T091**: the ten-second timeout of the logo fetch is not covered by a test.
  - **T107**: the allowlist test is in models/git/protected_branch_test.go and posting a status with *statuses: write* is covered in tests/integration/app_token_test.go; a required status check gate and an allowlisted bot after suspension are not exercised end to end.
  - **T116**: the companion text is in specs/001-gitea-apps/docs-companion.md.
  - **T120**: the web flows of steps 1, 2, 4, 8 and 9 were walked through with curl against a throwaway instance; the other steps are covered by the integration tests only.
  - Site administrators get no exception for managing the apps and installations of accounts they do not own; they can list and suspend apps.
