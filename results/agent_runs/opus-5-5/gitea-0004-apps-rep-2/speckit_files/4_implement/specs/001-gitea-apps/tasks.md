---

description: "Task list for Gitea Apps — installable integrations with their own identity"
---

# Tasks: Gitea Apps — installable integrations with their own identity

**Input**: Design documents from `/specs/001-gitea-apps/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. plan.md (Technical Context → Testing, Project Structure → `tests/`) and quickstart.md (Automated checks) name the unit, integration, migration and e2e tests, and AGENTS.md requires tests. Following AGENTS.md, write the fewest and fastest tests that cover the behaviour: prefer unit tests, aim for under 2s per integration test and under 4s for the e2e test, and extend an existing test where one fits.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Single Go monorepo at repository root (plan.md → Project Structure): `models/`, `modelmigration/`, `modules/`, `services/`, `routers/`, `templates/`, `options/locale/`, `tests/`.
- Every new `.go` file gets the Gitea copyright header with year 2026. Run `make fmt` after `.go` edits.
- New UI strings go only in `options/locale/locale_en-US.json`.
- Layering (plan.md → Constitution Check): `models/app` may import `models/user`, `models/repo`, `models/organization`, `models/webhook` and `modules/*`, but MUST NOT import `models/perm/access` or `models/git`. Both of those packages import `models/app`.

## Decisions taken during task generation

Nobody was available for questions, so these decisions were made here:

- `routers/api/v1/user/app.go` already exists and holds the personal access token handlers. plan.md lists it as a new file for `/user/installations`. User-to-server endpoints therefore go in the new file `routers/api/v1/user/installation.go`.
- Plan.md has one migration (`modelmigration/v29/v370.go`) that creates every table and column. So all XORM struct definitions, the migration and the shared fixtures go in Phase 2 (Foundational). Each story then adds its own queries, services and UI on top. The stories use the shared fixtures, so each one can be tested without the UI of earlier stories.
- Installation lifecycle events (`installation`, `installation_repositories`) are emitted in US5 (FR-027). Before that, Install, Suspend, Uninstall and selection changes work without emitting events. US5 then hooks event emission into them.
- The logo **upload** (FR-034) is part of the US1 registration form. The logo **URL download** (FR-032/033) is built in US7 (manifest) and reused in US8 (settings change).

## Decisions taken during implementation

Nobody was available for questions, so these decisions were made during `/speckit-implement`:

- T003/T018: the repository forbids adding rows to the shared fixtures ("DO NOT add more test data in the fixtures"). No app fixture files were added; tests create apps, keys, installations and tokens through the services and models, and the app tables are cleaned between tests because they have no fixture files.
- T032: `models/auth` cannot import `models/user` without an import cycle, so personal access tokens for app bots are refused in the API router (`routers/api/v1/user/app.go`).
- T033: `CountUsers` already counts only `UserTypeIndividual`, so bots are excluded without a change.
- T036/T037/T050: the shared handlers in routers/web/shared/app are registered directly for users and organizations (`addSettingsAppsRoutes` in routers/web/web.go), like the shared runner and secret pages, instead of adding wrapper files routers/web/user/setting/apps.go and routers/web/org/setting_apps.go. templates/user/settings/apps.tmpl and templates/org/settings/apps.tmpl wrap templates/shared/app/content.tmpl.
- T038/T049: the repository picker is a checkbox list of up to 1000 repositories of the account. It works without JavaScript; larger accounts can still choose *All repositories*.
- T039: the `/api/v1/app` routes select their own auth group by path in the API router. When `[apps] ENABLED = false`, app assertions are ignored so app routes answer 404, while installation and user-to-server tokens get 401.
- T048: app names whose slug is `new` or `manifest` are reserved because these are paths of the app settings pages.
- T074: the `member` event is accepted, but Gitea has no organization member hook event yet, so nothing is delivered for it.
- T075: the event fan-out and the `appPayload` wrapper live in services/webhook/app.go, because services/app → services/webhook → services/app would be an import cycle. services/app/event.go keeps the lifecycle senders.
- T079: replays are also accepted at `…/deliveries/replay/{uuid}`, the path used by the shared webhook delivery history template, which is reused as is.
- T093: the logo is stored on the bot user by `app_service.SetLogo`, which processes the image like `user_service.UploadAvatar`; calling `UploadAvatar` would make services/app import services/user, which imports services/app.
- T109: installation tokens with `commit_statuses: write` create statuses with the bot as creator without changes to routers/api/v1/repo/status.go (covered by `TestAppBranchProtection`).
- T115: the unit tests of the touched packages, the migration test `TestAddGiteaApps`, the `TestApp*` integration tests, a set of existing integration tests around the touched areas (OAuth2, webhooks, settings, explore, admin, releases, issues, branch protection) and the e2e test in Chromium, Firefox and WebKit pass on SQLite. The scenarios of quickstart.md are covered by these tests; a manual walk-through on a running instance was not done.
- T114: the companion docs repository is not part of this working tree, so no docs change or link could be produced here. The `[apps]` section in custom/conf/app.example.ini documents the options; the cheat sheet and the user guide are left to the pull request author.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration and package scaffolding

- [X] T001 Create the `[apps]` settings in modules/setting/apps.go as specified in contracts/configuration.md. Add the `Apps` struct and `loadAppsFrom(rootCfg)`. Clamp `INSTALLATION_TOKEN_LIFETIME` to 1h with a startup warning. Write the `MAX_LOGO_SIZE` default as `1 * 1024 * 1024`. Call the loader next to the other section loaders in modules/setting/setting.go
- [X] T002 [P] Document the `[apps]` section in custom/conf/app.example.ini, using the exact text from contracts/configuration.md
- [X] T003 [P] Create models/app/main_test.go, which calls `unittest.MainTest` with the app fixture files listed in T018

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, shared value types, doer kinds, audit actions, API structs and fixtures that every story needs

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Implement the `Permissions` and `Events` JSON value types in models/app/permission.go, as specified in data-model.md `Permissions` and data-model.md `Events`. Include the category/level validation, the forced `metadata: read`, the read-only `organization_members`, `Min`, `LessOrEqual`, `Raised` and `ToAccessTokenScope`, and `UnitMode` (mapping per research.md R7). Also add the event → required read category table from research.md R11. `Events` validation must return the error "event X needs Y: read"
- [X] T005 [P] Unit-test models/app/permission.go in models/app/permission_test.go as `TestPermissions*`: validation, `Min`, `Raised`, `ToAccessTokenScope` and event-permission validation (one table-driven test per function)
- [X] T006 [P] Define the `App` XORM struct in models/app/app.go and register it with `db.RegisterModel`. Use the column types, indexes and defaults of data-model.md App.id, App.owner_id, App.name, App.lower_name, App.slug, App.lower_slug, App.description, App.homepage_url, App.bot_user_id, App.oauth2_application_id, App.permissions, App.events, App.webhook_secret_encrypted, App.is_public, App.is_suspended, App.suspended_by, App.suspended_unix, App.created_unix and App.updated_unix. Add `GetAppByID`, `GetAppBySlug` (on `lower_slug`) and `GetAppByOAuth2ApplicationID`
- [X] T007 [P] Define the `AppKey` XORM struct in models/app/key.go, with the column types and the `UNIQUE(app_fp)` index from data-model.md AppKey.app_id, AppKey.fingerprint, AppKey.public_key, AppKey.created_unix and AppKey.last_used_unix
- [X] T008 [P] Define the `Installation` and `InstallationRepository` XORM structs in models/app/installation.go. Use the `UNIQUE(app_account)` and `UNIQUE(inst_repo)` indexes and the types of data-model.md Installation.app_id, Installation.account_id, Installation.repository_selection, Installation.permissions, Installation.events, Installation.pending_update, Installation.installer_id, Installation.is_suspended, Installation.suspended_by and Installation.suspended_unix, and of data-model.md InstallationRepository.installation_id and InstallationRepository.repo_id. Add the `RepositorySelection` constants (`1 = all`, `2 = selected`) and `EffectivePermissions(app)` / `EffectiveEvents(app)`, as defined in data-model.md Installation (effective = `Min`/intersection)
- [X] T009 [P] Define the `InstallationToken` XORM struct in models/app/token.go with the types and indexes of data-model.md InstallationToken.installation_id, InstallationToken.token_hash, InstallationToken.token_last_eight, InstallationToken.permissions, InstallationToken.repo_ids, InstallationToken.expires_unix and InstallationToken.created_unix
- [X] T010 [P] Define the `ManifestCode` XORM struct in models/app/manifest.go with the types and indexes of data-model.md ManifestCode.code_hash, ManifestCode.app_id, ManifestCode.private_key_encrypted, ManifestCode.client_secret_encrypted, ManifestCode.webhook_secret_encrypted and ManifestCode.expires_unix
- [X] T011 [P] Define the `AppRequest` XORM struct in models/app/request.go with the `UNIQUE(app_repo)` index and types of data-model.md AppRequest.app_id, AppRequest.repo_id, AppRequest.account_id, AppRequest.requester_id and AppRequest.created_unix
- [X] T012 [P] Define the `CommitAttribution` XORM struct in models/app/attribution.go with the `UNIQUE(repo_sha)` index and types of data-model.md CommitAttribution.repo_id, CommitAttribution.commit_sha, CommitAttribution.app_id and CommitAttribution.user_id
- [X] T013 [P] Add the `AppID` field to `Webhook` in models/webhook/webhook.go and `AppInstallationID` to `HookTask` in models/webhook/hooktask.go, as listed in data-model.md "Changes to existing tables" (`webhook.app_id`, `hook_task.app_installation_id`). Add `app_id = 0` to every default/system hook query in models/webhook/webhook_system.go and to the repository/owner hook list queries in models/webhook/webhook.go, so app hooks never show up as repository, org, default or system hooks
- [X] T014 [P] Add `ViaAppID int64` to `Issue` in models/issues/issue.go, `Comment` in models/issues/comment.go, `Review` in models/issues/review.go and `Release` in models/repo/release.go, as listed in data-model.md "Changes to existing tables" (`issue`/`comment`/`review`/`release` `.via_app_id`)
- [X] T015 Write migration 370 in modelmigration/v29/v370.go. Use frozen copies of the structs from T006–T014, create the tables `app`, `app_key`, `app_installation`, `app_installation_repo`, `app_installation_token`, `app_manifest_code`, `app_request` and `app_commit_attribution`, and add the columns `webhook.app_id`, `hook_task.app_installation_id`, and `via_app_id` on `issue`/`comment`/`review`/`release`. Register it as `newMigration(370, "Add Gitea Apps tables", v29.AddGiteaApps)` in modelmigration/migrations.go (depends on T006–T014)
- [X] T016 [P] Add a migration test in modelmigration/v29/v370_test.go that runs the migration on the base fixtures and checks that the new tables and columns exist (depends on T015)
- [X] T017 [P] Add the doer kinds `extDoerAppAssertion{AppID}`, `extDoerAppInstallation{TokenID}` and `extDoerAppUser{GrantID, AppID}` to models/user/user_extdata.go, encoded as data-model.md "Non-persisted doer data". Add constructors that also carry an `AccessTokenScope`, and add the accessors `GetDoerAppAssertionAppID`, `GetDoerAppInstallationTokenID`, `GetDoerAppUser` and `GetDoerViaAppID`. Teach `GetDoerPermissionUser` in models/user/user_system.go to decode the new kinds
- [X] T018 [P] Add fixtures models/fixtures/app.yml, app_key.yml, app_installation.yml and app_installation_repo.yml, plus empty app_installation_token.yml, app_manifest_code.yml, app_request.yml and app_commit_attribution.yml. Include a public app owned by user2 with bot user `fixture-app[bot]` (add that bot to models/fixtures/user.yml with `type: 4` and `prohibit_login: true`) and a linked `oauth2_application` row and app `webhook` row. Install it on org3 with *selected* repositories, and include one private app. Fix any existing tests whose user/webhook counts change
- [X] T019 [P] Add the new audit actions from research.md R19 (`app:add`, `app:update`, `app:remove`, `app:key:add`, `app:key:remove`, `app:installation:add/remove/suspend/unsuspend/repositories/accept/token`, `app:suspend`, `app:unsuspend`) to models/audit/action.go. Add owner scoping for them in services/audit/scoped.go, the same way OAuth2 application actions are scoped
- [X] T020 [P] Add the API structs `App`, `Installation`, `InstallationToken`, `CreateInstallationTokenOption`, `InstallationRepositories`, `UserInstallations` and `AppFromManifest` from contracts/rest-api.md → Structs to modules/structs/app.go, with swagger comments
- [X] T021 Add `ToApp`, `ToInstallation` and `ToInstallationToken` converters in services/convert/app.go. `installations_count` is only filled for app owners and site admins (FR-039). `Installation.permissions` = effective permissions and `pending_permissions` = raised categories (depends on T020)
- [X] T022 [P] Add the hook event types `installation` and `installation_repositories` to modules/webhook/type.go

**Checkpoint**: Schema migrates, fixtures load and `go test ./models/app/` passes. User stories can now start.

---

## Phase 3: User Story 1 - Register an app and authenticate as it (Priority: P1) 🎯 MVP

**Goal**: An owner registers an app, which creates its `<slug>[bot]` account, generates up to two keys and authenticates to `/api/v1/app` with an RS256 app assertion.

**Independent Test**: Register an app, generate a key, sign an assertion and call `GET /api/v1/app`; the response identifies the app. Tampered, expired, wrong-issuer or wrongly signed assertions get 401 (quickstart.md Scenario 1).

### Tests for User Story 1

- [X] T023 [P] [US1] Unit-test `VerifyAppAssertion` in services/app/assertion_test.go as `TestVerifyAppAssertion`, table-driven over: a valid assertion, a key of another app with this `iss`, a deleted key, HS256, a missing `kid`, `exp - iat > 600`, `iat > now + 60`, `exp < now - 60`, an app suspended instance-wide, and `[apps] ENABLED = false`
- [X] T024 [P] [US1] Integration test `TestAppAssertion` in tests/integration/app_assertion_test.go: register an app through the web form, check that the bot user exists, generate a key and call `GET /api/v1/app` with an assertion (200). Then check that a PAT on `/api/v1/app` → 401, the assertion on `/api/v1/user` → 401, a third key → error, a slug collision → error, and that PAT creation and password sign-in for the bot are refused

### Implementation for User Story 1

- [X] T025 [P] [US1] Add `CreateAppBotUser(ctx, slug)` to models/user/user_system.go (research.md R2). It creates `<slug>[bot]` with `Type = UserTypeBot`, `ProhibitLogin = true`, no password and public visibility. It skips `IsUsableUsername` for the full name but checks it for the slug, and checks `lower_name` uniqueness
- [X] T026 [P] [US1] Add `DeriveSlug(name)` and `ValidateAppName` to models/app/app.go, following research.md R3 and data-model.md App.name and App.slug. Also add `IsAppNameOrSlugTaken`, which checks data-model.md App.lower_name and App.lower_slug against existing apps and existing users named `<slug>[bot]`, plus `CountAppsByOwner` (data-model.md App.owner_id) and `ListAppsByOwner` ordered by `id`
- [X] T027 [P] [US1] Add key queries to models/app/key.go: `CountKeys`, `GetKeyByAppAndFingerprint` (lookup on data-model.md AppKey.app_id + AppKey.fingerprint together), `ListKeys`, `DeleteKey` and `UpdateKeyLastUsed`. The last one only writes when data-model.md AppKey.last_used_unix is older than one minute
- [X] T028 [US1] Implement `CreateApp`, `UpdateAppSettings` (name, homepage, description, webhook URL/active, callback URLs; permission/event changes are handled in US8) and `DeleteApp` in services/app/app.go. `CreateApp` runs in `db.WithTx` and does the following:
  - Enforces `ALLOW_USER_APPS` and `MAX_APPS_PER_OWNER` against data-model.md App.owner_id.
  - Validates data-model.md App.name, App.description and App.homepage_url, plus App.permissions and App.events through the T004 types.
  - Creates the bot (sets data-model.md App.bot_user_id) and a linked confidential `oauth2_application`, whose redirect URIs are the callback URLs, 1..10 of them (sets data-model.md App.oauth2_application_id).
  - Creates the app `webhook` row with `app_id` and stores the secret in data-model.md App.webhook_secret_encrypted via `secret.EncryptSecret`.
  - Writes audit `app:add`.

  `DeleteApp` follows research.md R20: delete installations, repos, tokens, manifest codes, requests, keys, the app hook and its tasks, and the OAuth2 app and its grants; deactivate the bot; audit `app:remove` (depends on T025, T026)
- [X] T029 [US1] Implement `GenerateKey` and `DeleteKey` in services/app/key.go, following research.md R4. `GenerateKey` makes an RSA-2048 key, returns the PKCS#1 PEM once and stores data-model.md AppKey.public_key (PKIX PEM) and AppKey.fingerprint (`SHA256:<base64>`). It enforces the two-key limit per data-model.md AppKey.app_id with a count inside `db.WithTx`; comment the MSSQL race from research.md R21. Both functions write audits (depends on T027)
- [X] T030 [US1] Implement `VerifyAppAssertion(ctx, token)` in services/app/assertion.go with `golang-jwt/jwt/v5`, following research.md R4 and contracts/rest-api.md → App assertion. Use RS256 only. The `kid` must be a key of the `iss` app. Enforce the lifetime and skew limits, reject apps suspended instance-wide (data-model.md App.is_suspended) and reject when the feature is disabled. Update the key's last-used time (depends on T027)
- [X] T031 [US1] Add the auth method `AppAssertion` in services/auth/app_assertion.go. It verifies the bearer JWT through T030, sets `ctx.Data["App"]`, and returns the bot user with `extDoerAppAssertion` doer data and no repository access (research.md R5) (depends on T030, T017)
- [X] T032 [P] [US1] Refuse app bots (`IsTypeBot()` and bot of an app) in PAT creation (models/auth/access_token.go `NewAccessToken`), SSH/GPG key creation (services/asymkey), and the password/login changes in admin user edit (routers/web/admin/users.go and services/user/update.go), as research.md R2 requires
- [X] T033 [P] [US1] Make sure bot users are left out of user counts that stand in for seats (SC-007). Check `CountUsers` in models/user/user.go and the site statistics in models/activities/statistic.go, and add a `UserTypeIndividual` filter wherever a count includes bots
- [X] T034 [P] [US1] Hide app-linked OAuth2 applications (`id NOT IN (SELECT oauth2_application_id FROM app)`) from the owner's OAuth2 application lists and edit handlers in models/auth/oauth2_list.go and routers/web/user/setting/oauth2_common.go, as research.md R9 requires
- [X] T035 [P] [US1] Add the web forms `CreateAppForm`, `EditAppForm` and `DeleteAppForm` in services/forms/app_form.go, with a logo file upload field (FR-034)
- [X] T036 [US1] Implement the shared app management handlers in routers/web/shared/app/app.go, as specified in contracts/web-ui.md → App management:
  - List owned apps (hide "New app" for users when `ALLOW_USER_APPS = false`, and show the limit when it is reached).
  - New/create, showing App ID and client ID after creation.
  - General settings with "Generate client secret" shown once, and edit/save.
  - The keys page with generate (downloads `<slug>.<date>.private-key.pem`) and delete.
  - Delete app, with the slug typed to confirm.
  - Logo upload through `user_service.UploadAvatar` on the bot user.

  Only owners of the owning account have access (FR-005) (depends on T028, T029, T035)
- [X] T037 [P] [US1] Add user and org entry points routers/web/user/setting/apps.go and routers/web/org/setting_apps.go that call T036. Register `/user/settings/apps/**` and `/org/{org}/settings/apps/**` in routers/web/web.go behind a `reqAppsEnabled` middleware that returns 404 when `[apps] ENABLED = false`
- [X] T038 [P] [US1] Create the templates templates/shared/app/list.tmpl, new.tmpl, edit.tmpl and keys.tmpl, the wrappers templates/user/settings/apps.tmpl and templates/org/settings/apps.tmpl, and "Apps" entries in templates/user/settings/navbar.tmpl and templates/org/settings/navbar.tmpl. Show permissions as none/read/write radios per category. Event checkboxes stay disabled until the required category is read (FR-025). Use `tw-*`/`flex-*` helpers
- [X] T039 [US1] Add `GET /api/v1/app` in routers/api/v1/app/app.go. Register the `/app` route group in routers/api/v1/api.go with its own auth group that contains only `AppAssertion`, so every other credential gets 401 (FR-007). Return 404 when the feature is disabled. Register the response in routers/api/v1/swagger/app.go and options.go (depends on T031, T021)
- [X] T040 [US1] Add US1 strings (app form labels, errors for slug taken / limit reached / two-key limit, key download notice) to options/locale/locale_en-US.json

**Checkpoint**: US1 works on its own. An app can be registered and can authenticate as itself.

---

## Phase 4: User Story 2 - Install an app on selected repositories (Priority: P1)

**Goal**: Owners install public apps (or their own private apps) on their account, on all or selected repositories. Repository admins see the installations and can request an app.

**Independent Test**: Install a public app on an organization with a repository selection. The installation shows up for the owner and for admins of covered repositories, and `GET /api/v1/app/installations` lists it (quickstart.md Scenario 2).

### Tests for User Story 2

- [X] T041 [P] [US2] Integration test `TestAppInstall` in tests/integration/app_install_test.go, using the T018 fixtures: an org owner installs a public app with a selection and is redirected to the callback with `installation_id`; installing again redirects to the existing installation; installing a private app on another account → refused; a non-owner member install/change → 404; the repo admin Apps page lists the installation and a request notifies owners; `GET /api/v1/app/installations` with an assertion lists it
- [X] T042 [P] [US2] e2e test tests/e2e/app-install.test.ts: as an org owner, open `/-/apps/{slug}`, click Install, pick the org, pick *Selected repositories* with two repositories and confirm. Assert the installation page lists both repositories, using semantic locators

### Implementation for User Story 2

- [X] T043 [P] [US2] Add installation queries to models/app/installation.go: `GetInstallationByID`, `GetInstallationByAppAndAccount` (relies on the unique data-model.md Installation.app_id + Installation.account_id), `ListInstallationsByApp` and `ListInstallationsByAccount` (paginated, ordered by `id`), `CountInstallationsByApp`, `IsRepoCovered(inst, repo)` (data-model.md Installation.repository_selection plus `repo.OwnerID == account_id`), `ListSelectedRepoIDs`, and `AddSelectedRepos`/`RemoveSelectedRepos` (data-model.md InstallationRepository.repo_id must belong to the installation account)
- [X] T044 [P] [US2] Add request queries to models/app/request.go: `CreateAppRequest` (unique per data-model.md AppRequest.app_id + AppRequest.repo_id; sets AppRequest.account_id to the repository owner), `ListRequestsByAccount`, `DeleteRequest` and `DeleteRequestsForAppAndAccount`
- [X] T045 [US2] Implement `Install`, `UpdateRepositorySelection` and `CanInstall` in services/app/install.go:
  - Ownership follows research.md R16: the user itself, or org Owners team.
  - A private app (data-model.md App.is_public false) is installable only on the app's owner account (FR-009).
  - An existing installation for the same account is returned, not duplicated (FR-010).
  - Accepted data-model.md Installation.permissions and Installation.events are copied from the app.
  - Sets Installation.installer_id.
  - Deletes matching app requests.
  - Writes audits `app:installation:add` and `app:installation:repositories`.

  (depends on T043, T044)
- [X] T046 [US2] Implement `RequestApp` in services/app/request.go and send the request email from services/mailer/mail_app.go with templates/mail/app/request.tmpl to all owners of the repository's account (FR-013) (depends on T044)
- [X] T047 [P] [US2] Add the App directory: `GET /explore/apps` in routers/web/explore/apps.go and templates/explore/apps.tmpl. It lists public apps with name search, for signed-in users only, without install counts (FR-039). Add the tab to templates/explore/navbar.tmpl
- [X] T048 [P] [US2] Add the app page `GET /-/apps/{slug}` in routers/web/app/app.go and templates/app/view.tmpl, with logo, description, owner, homepage and an Install button. Add templates/shared/app/permission_list.tmpl, which renders permissions and events in plain language ("Read and write releases", "Receive push events"). Private apps return 404 unless the viewer owns them
- [X] T049 [US2] Add the install flow in routers/web/app/install.go with templates/app/install_account.tmpl and templates/app/install.tmpl, following contracts/web-ui.md → Directory and install flow:
  - Pick an account.
  - Show the permission/event summary.
  - Offer *All repositories* or *Selected repositories*, reusing the existing repository search dropdown.
  - Redirect to the existing installation if there is one.
  - On success, redirect to the first callback URL with `?installation_id=<id>&setup_action=install`.

  Register the routes in routers/web/web.go (depends on T045, T048)
- [X] T050 [US2] Add installation management for owners in routers/web/shared/app/installation.go with templates/shared/app/installations.tmpl and templates/shared/app/installation.tmpl: the list with pending app requests, the detail page, `POST …/installations/{id}/repositories` and `POST …/installations/requests/{id}/dismiss`. Add user and org wrappers in routers/web/user/setting/apps.go and routers/web/org/setting_apps.go, routes in routers/web/web.go and an "Installations" navbar entry. Non-owners get 404 (FR-012) (depends on T045)
- [X] T051 [US2] Add the "Installations" tab of app settings (account, selection, status, install count) to routers/web/shared/app/app.go and templates/shared/app/app_installations.tmpl (FR-039)
- [X] T052 [P] [US2] Add repository settings → Apps in routers/web/repo/setting/apps.go and templates/repo/settings/apps.tmpl: covering installations, shown read-only for non-owners, a "Request an app" search, and `POST /{owner}/{repo}/settings/apps/request` calling T046. Register the routes in routers/web/web.go and add the navbar entry in templates/repo/settings/navbar.tmpl (depends on T046)
- [X] T053 [US2] Add API `GET /app/installations` and `GET /app/installations/{installation_id}` to routers/api/v1/app/installation.go (404 if the installation belongs to another app), and the public `GET /apps/{app_slug}` to routers/api/v1/app/app.go (`installations_count` only for owners and site admins). Register them in routers/api/v1/api.go and routers/api/v1/swagger/app.go (depends on T043, T039)
- [X] T054 [US2] Add US2 strings (plain-language permission/event phrases, install flow, request notices) to options/locale/locale_en-US.json

**Checkpoint**: US1 and US2 work. Apps can be installed and the installations are visible.

---

## Phase 5: User Story 3 - Use short-lived installation tokens as the bot (Priority: P1)

**Goal**: An app exchanges an assertion for a `gtis_` token that acts as its bot on REST, Git HTTP, LFS and packages, limited to the covered repositories and permissions and re-checked on every request.

**Independent Test**: Issue a token for a selected-repository installation with `contents: write`. Push to a selected repository succeeds as the bot. Push to an unselected repository, use of an ungranted permission, use after expiry and use after revocation all fail (quickstart.md Scenario 3).

### Tests for User Story 3

- [X] T055 [P] [US3] Extend models/perm/access/repo_permission_test.go with a table-driven test for installation-token doers, using the T018 fixtures. Cover: a covered repo with the token permission ∩ effective, an uncovered repo, a repo outside the token's `repo_ids`, a suspended installation, a suspended app, and an expired token
- [X] T056 [P] [US3] Integration test `TestAppInstallationToken` in tests/integration/app_token_test.go, using the T018 fixtures:
  - Issue a token through `POST /api/v1/app/installations/{id}/access_tokens`.
  - API write on a covered repo succeeds, with the bot as author.
  - An uncovered repo → 404; a missing permission → 403/404.
  - Git HTTP push as `x-access-token`, an LFS upload and a generic package upload all work.
  - Narrowing works, and over-narrowing → 422.
  - `GET /installation/repositories` lists the covered repos.
  - `DELETE /installation/token` → the next call is 401.
  - An expired token (set `expires_unix` back) → 401.
  - `/api/v1/user/settings` and `/api/v1/users/{bot}/tokens` → 403.

### Implementation for User Story 3

- [X] T057 [P] [US3] Add token queries to models/app/token.go: `CreateToken`, `GetTokenByHash` (lookup on data-model.md InstallationToken.token_hash; reject when InstallationToken.expires_unix ≤ now), `DeleteToken`, `DeleteTokensByInstallation`, `DeleteTokensByApp` and `DeleteExpiredTokens`
- [X] T058 [US3] Implement `IssueInstallationToken`, `VerifyInstallationToken` and `RevokeInstallationToken` in services/app/token.go, following research.md R8 and FR-015/016:
  - Generate `gtis_` + 40 hex and store data-model.md InstallationToken.token_hash (hex SHA-256) and InstallationToken.token_last_eight.
  - Compute effective permissions and the selection. Narrow by `repositories`/`repository_ids` into InstallationToken.repo_ids (must be ⊆ the selection) and by `permissions` into InstallationToken.permissions (must be `LessOrEqual` the effective permissions). Exceeding either returns a typed error for 422.
  - Set InstallationToken.expires_unix = now + `INSTALLATION_TOKEN_LIFETIME`.
  - Refuse issuing when data-model.md Installation.is_suspended or App.is_suspended is set (403).
  - Write audit `app:installation:token` with the installation, repo count and permissions (FR-041).
  - `VerifyInstallationToken` checks the validity rule in data-model.md InstallationToken (row exists, not expired, installation active, app not suspended, feature enabled).

  (depends on T057, T043)
- [X] T059 [US3] In services/auth/oauth2.go (`userFromToken`) and services/auth/basic.go (`VerifyAuthToken`), add an early branch for the `gtis_` prefix that calls `VerifyInstallationToken`. It returns the bot user with `extDoerAppInstallation{TokenID}` and scope `token.permissions.ToAccessTokenScope()`, so REST, Git HTTP, LFS and the package registry accept the token (research.md R5) (depends on T058, T017)
- [X] T060 [US3] Add `getAppInstallationRepoPermission` to models/perm/access/repo_permission.go and dispatch to it from `GetDoerRepoPermission` for installation doers (research.md R6). On every call it loads the token, installation and app (memoised in the request cache) and denies unless the repo is covered and within `repo_ids`. Unit modes = `Min(token, installation accepted, app current)` mapped via `UnitMode` (depends on T043, T057)
- [X] T061 [US3] Enforce the `packages` permission for installation doers in services/context/package.go (packages owned by the installation account only; packages linked to an uncovered repository are denied), as described in research.md R7 → Packages (depends on T060)
- [X] T062 [US3] Add a `reqNotAppCredential()` middleware in routers/api/v1/api.go and apply it to the PAT, deploy key, `/user/keys`, `/user/gpg_keys`, `/user/applications/oauth2`, `/user/settings`, `/user/emails` and `/admin` route groups, as listed in contracts/rest-api.md → Forbidden for app credentials. Also reject app credentials in the web session-only app/installation management routes (depends on T059)
- [X] T063 [US3] Add API `POST /app/installations/{installation_id}/access_tokens` to routers/api/v1/app/installation.go, and `GET /installation/repositories` and `DELETE /installation/token` (installation token auth only) to routers/api/v1/app/installation_token.go (FR-019). Register them in routers/api/v1/api.go and routers/api/v1/swagger/app.go (depends on T058)
- [X] T064 [P] [US3] Register a daily cron task `cleanup_expired_app_tokens` in services/cron/tasks_basic.go. It deletes expired installation tokens (data-model.md InstallationToken.expires_unix) and manifest codes (data-model.md ManifestCode.expires_unix). Add the task name string to options/locale/locale_en-US.json

**Checkpoint**: US1–US3 work. Apps can replace machine users for API and Git access.

---

## Phase 6: User Story 4 - Suspend or uninstall instantly (Priority: P1)

**Goal**: Owners can suspend, unsuspend and uninstall an installation, and site admins can suspend an app instance-wide. All of these take effect immediately.

**Independent Test**: With a valid installation token, suspend the installation. The next request with the token fails and no further events are delivered (quickstart.md Scenario 4).

### Tests for User Story 4

- [X] T065 [P] [US4] Integration test `TestAppSuspend` in tests/integration/app_suspend_test.go, using the T018 fixtures:
  - Suspending the installation → the token gets 401 and a new token request gets 403.
  - Unsuspending → a new token works and the old one stays invalid.
  - Removing a repo from the selection → 404 on that repo with an existing token.
  - An admin suspending the app → assertion and token both 401.
  - Uninstalling → token 401.
  - A non-owner member POSTs to suspend → 404.

### Implementation for User Story 4

- [X] T066 [US4] Implement `Suspend`, `Unsuspend` and `Uninstall` in services/app/install.go:
  - Suspend sets data-model.md Installation.is_suspended, Installation.suspended_by and Installation.suspended_unix and deletes all tokens.
  - Unsuspend clears them.
  - Uninstall deletes the tokens, the selected repo rows and the installation in `db.WithTx`.
  - Each writes its audit, following the state diagram in data-model.md Installation.

  (depends on T045, T057)
- [X] T067 [US4] Implement `SuspendApp` and `UnsuspendApp` in services/app/app.go. They set data-model.md App.is_suspended, App.suspended_by and App.suspended_unix, delete every installation token of the app, and write system-scoped `app:suspend`/`app:unsuspend` audits (FR-014) (depends on T057)
- [X] T068 [US4] Add Suspend, Unsuspend and Uninstall buttons and `POST …/installations/{id}/suspend|unsuspend|delete` handlers to routers/web/shared/app/installation.go and templates/shared/app/installation.tmpl, restricted to account owners (FR-012) (depends on T066, T050)
- [X] T069 [P] [US4] Add site administration → Apps: `GET /-/admin/apps` and `POST /-/admin/apps/{id}/suspend|unsuspend` in routers/web/admin/apps.go, with templates/admin/app/list.tmpl and an entry in templates/admin/navbar.tmpl. The list shows the owner, visibility, install count and status. Register the routes in routers/web/web.go (depends on T067)
- [X] T070 [US4] Remove repositories from installation selections when they are deleted (services/repository/delete.go) or transferred (services/repository/transfer.go). On account deletion, delete installations on that account and apps owned by a deleted user, in services/user/delete.go and services/org/org.go `DeleteOrganization`. Org-owned apps are kept when individual owners leave (research.md R20) (depends on T066, T028)
- [X] T071 [US4] Make sure the user-to-server path (added in US6) and the assertion (T030) check data-model.md App.is_suspended. Add a shared `IsAppActive(app)` helper in services/app/app.go that both call
- [X] T072 [US4] Add US4 strings (suspend/uninstall confirmations, admin page) to options/locale/locale_en-US.json

**Checkpoint**: All P1 stories work. This is a shippable MVP with its safety net.

---

## Phase 7: User Story 5 - Receive one event stream for all installations (Priority: P2)

**Goal**: Every subscribed event for a covered repository is delivered once to the app webhook with an `installation` object, signed with the app secret, and lifecycle events are always delivered.

**Independent Test**: Install the app on two accounts and push to a covered repository in each and to an uncovered one. Exactly two signed deliveries arrive, each with the right installation (quickstart.md Scenario 5).

### Tests for User Story 5

- [X] T073 [P] [US5] Integration test `TestAppEvents` in tests/integration/app_events_test.go. Use a local `httptest` receiver allowed through `[webhook] ALLOWED_HOST_LIST`. Check:
  - Pushes to a covered repo on two installations and to an uncovered repo → exactly two `push` deliveries with the right `installation.id`/`account` and a valid `X-Hub-Signature-256`.
  - A suspended installation → only `installation.suspend` is delivered.
  - An `installation_repositories.removed` event is delivered on a selection change.
  - Subscribing to `issues` without the issues permission → form error.

### Implementation for User Story 5

- [X] T074 [P] [US5] Add the subscription event → `webhook_module.HookEventType` mapping from contracts/webhook-events.md → Subscribable events to models/app/permission.go (data-model.md `Events`)
- [X] T075 [US5] Implement `CoveringInstallations(ctx, repo|owner)` and the `appPayload` wrapper in services/app/event.go. `CoveringInstallations` returns active installations of non-suspended apps with an active hook. `appPayload` implements `api.Payloader` and whose `JSONPayload` adds `"installation": {"id", "account"}`. Add `SendInstallationEvent` and `SendInstallationRepositoriesEvent`, which send the lifecycle payloads from contracts/webhook-events.md and bypass subscriptions. Add the payload structs to modules/structs/app.go (depends on T043, T074)
- [X] T076 [US5] Extend `PrepareWebhooks` in services/webhook/webhook.go with an app fan-out step after system hooks, following contracts/webhook-events.md → Delivery rule. For each covering installation whose effective events include the event and whose required category is ≥ read, call `PrepareWebhook` with the wrapped payload and set `HookTask.AppInstallationID`. Owner-only events (member) use the owner's installation. Respect `[security] DISABLE_WEBHOOKS` (depends on T075)
- [X] T077 [US5] In services/webhook/deliver.go: when `w.AppID > 0`, sign with the decrypted data-model.md App.webhook_secret_encrypted and add the `X-Gitea-Hook-Installation-Target-Type`, `X-GitHub-Hook-Installation-Target-Type` and `X-GitHub-Hook-Installation-Target-ID` headers. Mark tasks for suspended or deleted installations, or suspended apps, as delivered-not-succeeded with "installation inactive", except `installation` lifecycle events (research.md R11) (depends on T075)
- [X] T078 [US5] Call the T075 lifecycle senders from `Install` (created), `Uninstall` (deleted, sent before deletion), `Suspend` (suspend, sent while still allowed), `Unsuspend` (unsuspend) and `UpdateRepositorySelection` (added/removed, including all ↔ selected switches) in services/app/install.go, and from `DeleteApp` in services/app/app.go (best-effort deleted) (depends on T075, T066)
- [X] T079 [US5] Add the "Recent deliveries" tab in routers/web/shared/app/app.go with templates/shared/app/deliveries.tmpl. List `hook_task` rows of the app hook, newest first and filterable by installation (add the filter to models/webhook/hooktask.go), with request/response/status, reusing templates/repo/settings/webhook/history.tmpl. Add `POST …/deliveries/{uuid}/replay` via `ReplayHookTask` (FR-028)
- [X] T080 [US5] Show the "event X needs Y: read" validation error from T004 next to the events field on app create/edit in routers/web/shared/app/app.go, and add the strings to options/locale/locale_en-US.json (US5-3)

**Checkpoint**: Apps receive events for all installations without per-repository webhooks.

---

## Phase 8: User Story 6 - Act on behalf of a user (Priority: P2)

**Goal**: Users authorize the app through the existing OAuth2 flow. The app's user-to-server token acts as the user with the lesser of the user's and the installation's access, and the content it creates shows a "via App" badge.

**Independent Test**: Authorize as a user with write on one covered repo and read on another. Creating a release works on the first and fails on the second, and the release shows the user with a "via App" badge (quickstart.md Scenario 6).

### Tests for User Story 6

- [X] T081 [P] [US6] Extend models/perm/access/repo_permission_test.go with app-user doer cases: covered and user-writable → `Min`; covered but user read-only → read; user-readable but not covered → no access; installation suspended → no access
- [X] T082 [P] [US6] Integration test `TestAppUserToServer` in tests/integration/app_user_to_server_test.go:
  - Run the authorization code flow with the fixture app's client credentials; check `expires_in = 28800` and that a refresh token is present.
  - Create a release on a writable covered repo → 201, and the API shows `performed_via_app`.
  - Create on a read-only repo → 403/404; on an uncovered repo → 404.
  - `GET /api/v1/user/installations` lists the installation.
  - After revoking the grant → 401.

### Implementation for User Story 6

- [X] T083 [US6] In services/oauth2_provider/access_token.go `NewAccessTokenResponse`, use `[apps] USER_TOKEN_LIFETIME` for grants whose application is linked to an app (via `app_model.GetAppByOAuth2ApplicationID`). Refresh tokens keep `[oauth2] REFRESH_TOKEN_EXPIRATION_TIME` (research.md R9)
- [X] T084 [US6] In services/auth/oauth2.go, recognise OAuth2 grants of app-linked applications. Return the human user with `extDoerAppUser{GrantID, AppID}` and a scope derived from the effective permissions. Reject when `IsAppActive` (T071) fails or the feature is disabled, and ignore the client-requested scopes (research.md R5, R9) (depends on T017, T083)
- [X] T085 [US6] Add the app-user branch to `GetDoerRepoPermission` in models/perm/access/repo_permission.go. Call `GetIndividualUserRepoPermission`, then take the per-unit `Min` with the effective permissions of the active installation of that app on `repo.OwnerID`. No covering active installation, or the user cannot read the repo → no access (FR-023) (depends on T060)
- [X] T086 [P] [US6] Show "<App> wants to act on your behalf" on the consent screen for app-linked clients in routers/web/auth/oauth2_provider.go and templates/user/auth/grant.tmpl. In the "Authorized OAuth2 applications" list in routers/web/user/setting/applications.go and its template, label app authorizations "via app"
- [X] T087 [US6] Add `GET /user/installations` and `GET /user/installations/{installation_id}/repositories` (user-to-server token only) in the new file routers/api/v1/user/installation.go. Register them in routers/api/v1/api.go and routers/api/v1/swagger/app.go (depends on T084, T085)
- [X] T088 [US6] Set `ViaAppID` from `user_model.GetDoerViaAppID(doer)` (data-model.md "Changes to existing tables" `via_app_id`) in `issue_service.NewIssue` (services/issue/issue.go), `CreateIssueComment` (services/issue/comments.go), `SubmitReview` (services/pull/review.go) and `release_service.CreateRelease` (services/release/release.go). Insert a `CommitAttribution` row (data-model.md CommitAttribution.repo_id, CommitAttribution.commit_sha, CommitAttribution.app_id, CommitAttribution.user_id) in `ChangeRepoFiles` (services/repository/files/update.go). Add the insert/get queries to models/app/attribution.go (depends on T017)
- [X] T089 [US6] Add `performed_via_app` to the `Issue`, `Comment`, `PullReview` and `Release` API structs in modules/structs and fill it in their converters in services/convert. Run `make generate-swagger` (depends on T021, T088)
- [X] T090 [P] [US6] Add templates/shared/via_app_badge.tmpl, which links to `/-/apps/{slug}`, and include it next to the author in the issue/comment/review views (templates/repo/issue/view_content/comments.tmpl and conversation.tmpl), the release list (templates/repo/release/list.tmpl) and the commit page (templates/repo/commit_page.tmpl, looked up via `CommitAttribution`). Load the apps in the corresponding routers in batches (depends on T088)

**Checkpoint**: Portal-style apps can act for users without exceeding the user's own access.

---

## Phase 9: User Story 7 - Create an app from a manifest (Priority: P2)

**Goal**: A website posts a manifest. The user confirms on a Gitea page and is redirected back with a one-time code that the site exchanges for credentials.

**Independent Test**: Post a valid manifest, confirm, follow the redirect and exchange the code. The credentials authenticate as the new app, and a second exchange fails (quickstart.md Scenario 7).

### Tests for User Story 7

- [X] T091 [P] [US7] Unit-test `FetchLogo` in services/app/logo_test.go with an `httptest` server and a test egress policy allowing loopback. Cover: success → 256×256; 404; non-image; larger than `MAX_LOGO_SIZE`; six redirects; a redirect to a disallowed host. Assert that `LogoFetchError` never contains body bytes
- [X] T092 [P] [US7] Integration test `TestAppManifest` in tests/integration/app_manifest_test.go:
  - A cross-site POST without a session → 303 to confirm, and nothing is created.
  - The confirm GET shows the fields and per-field errors with the received value.
  - The confirm POST creates the app and redirects with `code` and `state`.
  - `POST /api/v1/app-manifests/{code}/conversions` → 201 with `pem`, and a repeat → 404.
  - A non-owner org manifest → 404.

### Implementation for User Story 7

- [X] T093 [P] [US7] Implement `FetchLogo(ctx, url)` in services/app/logo.go, following research.md R14 and FR-032/033: use `egress.NewSecurityPolicy("app-logo")`, re-check each of at most five redirects, a 10s timeout and a `MAX_LOGO_SIZE + 1` read limit; require 200 and a sniffed `image/*` type; return a typed `LogoFetchError{Status, ContentType, Size, Reason}`. Store the result with `avatar.ProcessAvatarImage` + `user_service.UploadAvatar` on the bot user
- [X] T094 [P] [US7] Add manifest code queries to models/app/manifest.go: `CreateManifestCode` and `ExchangeManifestCode`. The exchange is a conditional `DELETE … WHERE code_hash=? AND expires_unix>?` that requires 1 affected row before returning the selected row in the same transaction, per data-model.md ManifestCode.code_hash and ManifestCode.expires_unix (10 minutes)
- [X] T095 [US7] Implement `ParseManifest` and `CreateAppFromManifest` in services/app/manifest.go, following contracts/web-ui.md → Manifest flow:
  - `ParseManifest` takes at most 64 KiB of JSON. It reports per-field errors with the received values, using the validations of data-model.md App.name, App.description, App.homepage_url, App.permissions and App.events. Unknown top-level keys are warnings. Default `redirect_url` = homepage (must be http(s)). A webhook secret is generated when the manifest has none.
  - `CreateAppFromManifest` calls `CreateApp` + `GenerateKey` + optional `FetchLogo`, and stores a code with data-model.md ManifestCode.private_key_encrypted, ManifestCode.client_secret_encrypted and ManifestCode.webhook_secret_encrypted encrypted with `SecretKey`. It returns the code.

  (depends on T028, T029, T093, T094)
- [X] T096 [US7] Add the manifest handlers in routers/web/shared/app/manifest.go with templates/shared/app/manifest_confirm.tmpl:
  - The entry `POST …/apps/manifest`: cross-origin allowed, no session and no side effects; it responds 303 to the confirm URL with the manifest base64url-encoded.
  - `GET …/apps/manifest/confirm`: sign-in required, owner check (404 otherwise), shows fields, the owning account, the redirect destination and field errors, with no outbound request.
  - `POST …/apps/manifest/confirm`: CSRF-protected. It creates the app, re-renders logo failures with status/type/size and a "Create without logo" option, and redirects to `redirect_url?code=…&state=…`.

  Register the routes for users and orgs in routers/web/web.go, with the entry POST exempted from cross-origin protection (depends on T095)
- [X] T097 [US7] Add the unauthenticated `POST /api/v1/app-manifests/{code}/conversions` in routers/api/v1/app/manifest.go, returning `AppFromManifest` (201) or 404. Register it in routers/api/v1/api.go and routers/api/v1/swagger/app.go (depends on T095)
- [X] T098 [US7] Add US7 strings (confirmation page, field errors, logo failure) to options/locale/locale_en-US.json

**Checkpoint**: Apps can be created in one confirmation click.

---

## Phase 10: User Story 8 - Evolve an app safely (Priority: P3)

**Goal**: Lowered permissions and events apply at once. Raised or added ones wait for owner acceptance, and owners are notified.

**Independent Test**: Raise `issues` from read to write. Tokens keep read until an owner accepts, after which new tokens carry write (quickstart.md Scenario 8).

### Tests for User Story 8

- [X] T099 [P] [US8] Integration test `TestAppPermissionUpdate` in tests/integration/app_permission_update_test.go, using the T018 fixtures:
  - Raise a permission and add an event → `pending_update` is set, a new token still has the old level and an email is queued to the owners.
  - Accept → a new token has the raised level.
  - Lower `contents` → an existing token can no longer push.

### Implementation for User Story 8

- [X] T100 [US8] Extend `UpdateAppSettings` in services/app/app.go with permission/event/visibility/logo changes, following research.md R12:
  - Validate through T004.
  - For lowered or removed categories and events, clamp every installation's data-model.md Installation.permissions and Installation.events.
  - For raised or added ones, set data-model.md Installation.pending_update on all installations and notify owners.
  - Switching data-model.md App.is_public to private notifies the owners of other accounts.
  - A changed logo URL calls `FetchLogo`.
  - Write audit `app:update` with the changed fields (FR-041).

  (depends on T028, T093)
- [X] T101 [US8] Implement `AcceptUpdate` in services/app/install.go. It copies the app's permissions and events into the installation, clears data-model.md Installation.pending_update, sends `installation.new_permissions_accepted` and writes audit `app:installation:accept` (depends on T075)
- [X] T102 [P] [US8] Add the emails `SendAppPermissionsUpdatedMail` and `SendAppVisibilityChangedMail` to services/mailer/mail_app.go, with templates/mail/app/permissions_updated.tmpl (listing the diff) and templates/mail/app/visibility_changed.tmpl
- [X] T103 [US8] On the installation page (templates/shared/app/installation.tmpl, routers/web/shared/app/installation.go), mark changed lines **Updated**, add an Accept button and `POST …/installations/{id}/accept`. Show the pending updates and requests count on the Installations navbar entry and a dashboard notice for owners in routers/web/user/home.go and templates/user/dashboard/dashboard.tmpl (research.md R12) (depends on T101)
- [X] T104 [US8] Add the logo URL field to the edit form (services/forms/app_form.go, templates/shared/app/edit.tmpl), show `LogoFetchError` without the body, and add the US8 strings to options/locale/locale_en-US.json

**Checkpoint**: App permissions can evolve without silently raising access.

---

## Phase 11: User Story 9 - Let bots pass branch protection and post statuses (Priority: P3)

**Goal**: Bots of installed apps can be put on branch-protection allowlists, and their commit statuses satisfy required checks.

**Independent Test**: Add the bot to a push allowlist. A push with its installation token to the protected branch succeeds, and fails without the entry (quickstart.md Scenario 9).

### Tests for User Story 9

- [X] T105 [P] [US9] Integration test `TestAppBranchProtection` in tests/integration/app_branch_protection_test.go, using the T018 fixtures:
  - Push with the installation token to a protected branch fails; after adding the bot to the push allowlist it succeeds.
  - Saving the allowlist with a bot of an app that is not installed drops it.
  - A posted status with context `x` satisfies a required check `x`.

### Implementation for User Story 9

- [X] T106 [US9] Add `ListInstalledAppBotsForOwner(ctx, ownerID)` to models/app/installation.go, which returns the bot users of active installations on the account (depends on T043)
- [X] T107 [US9] Append the T106 bots to `PushUsers`, `ForcePushUsers`, `MergeUsers` and `BypassCheckUsers` in routers/web/repo/setting/protected_branch.go (FR-037) (depends on T106)
- [X] T108 [US9] In `updateUserWhitelist` in models/git/protected_branch.go, keep a bot user ID when its app has an active installation on `repo.OwnerID`, instead of requiring individual code write (research.md R18) (depends on T106)
- [X] T109 [US9] Confirm that the commit status creation route accepts installation tokens with `commit_statuses: write` (scope `commit_status` from T004 `ToAccessTokenScope`) and records `creator_id` = bot. Change routers/api/v1/repo/status.go only if T105 shows a gap (FR-038)

**Checkpoint**: All user stories work on their own.

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Checks and loose ends across all stories

- [X] T110 [P] On the bot profile page, link to `/-/apps/{slug}` (routers/web/user/profile.go, templates/user/profile.tmpl), and check that bot names with brackets are path-escaped in links (research.md R2)
- [X] T111 [P] Check that `[apps] ENABLED = false` gives 404 on every app web/API route and 401 for installation and user-to-server tokens, and that data is kept. Extend `TestAppAssertion` in tests/integration/app_assertion_test.go with this case (quickstart.md Scenario 10)
- [X] T112 Run `make generate-swagger` and `make swagger-check` and commit templates/swagger/v1_json.tmpl
- [X] T113 Run `make fmt`, `make lint-go`, `make lint-templates`, `make lint-js` and `make lint-css` and fix the findings at their cause
- [X] T114 Prepare the companion docs-repository change for the `[apps]` configuration cheat sheet and a user-facing "Gitea Apps" guide (concise, no implementation details). Record the link for the PR description
- [X] T115 Run the automated checks in quickstart.md (unit, integration, migration and e2e tests) and walk through Scenarios 1–10 on a local instance

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories (single migration, shared types and fixtures).
- **User Stories (Phase 3+)**: All depend on Foundational. Thanks to the T018 fixtures, each story's tests use fixture apps and installations rather than the UI of earlier stories.
- **Polish (Phase 12)**: Depends on the stories being delivered.

### User Story Dependencies

- **US1 (P1)**: After Foundational. No other story needed.
- **US2 (P1)**: After Foundational. Uses `GetAppBySlug` (T006) and fixture apps. The app-page Install button needs no US1 UI.
- **US3 (P1)**: After Foundational. Needs `VerifyAppAssertion` and the `/app` route group from US1 (T030, T031, T039) and the installation queries from US2 (T043).
- **US4 (P1)**: Needs `Install` (T045) and the installation page (T050) from US2, and the token queries (T057) from US3.
- **US5 (P2)**: Needs the installation queries (T043). T078 hooks into the US2/US4 services (T045, T066).
- **US6 (P2)**: Needs the repository permission dispatch from US3 (T060) and `IsAppActive` from US4 (T071).
- **US7 (P2)**: Needs `CreateApp` and `GenerateKey` from US1 (T028, T029).
- **US8 (P3)**: Needs US1's `UpdateAppSettings` (T028), US5's lifecycle sender (T075) and US7's `FetchLogo` (T093). If US8 is done before US7, implement T093 first.
- **US9 (P3)**: Needs the installation queries (T043) and installation tokens (US3) for its test.

### Within Each User Story

- Write the tests first and check that they fail before implementing.
- Order: models → services → auth/permission → routers → templates → locale.
- Finish a story before moving to the next priority.

### Parallel Opportunities

- Phase 1: T002 and T003 run in parallel after T001.
- Phase 2: T005–T014 and T017–T020 and T022 are separate files and can run in parallel once T004 exists. T015 waits for the structs, then T016 runs.
- US1: T023/T024 tests, T025/T026/T027 models, and T032/T033/T034/T035 run in parallel. T037/T038 run in parallel after T036.
- US2: T041/T042, T043/T044 and T047/T048/T052 run in parallel.
- US3: T055/T056, T057 and T064 run in parallel.
- US4: T069 runs in parallel with T068.
- US6: T081/T082, T086 and T090 run in parallel.
- US7: T091/T092 and T093/T094 run in parallel.
- After US3, US5, US6 and US7 can be worked on in parallel by different people. They touch disjoint files except `options/locale/locale_en-US.json`, `routers/web/web.go` and `routers/api/v1/api.go`, so merge those carefully.

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "Unit-test VerifyAppAssertion in services/app/assertion_test.go"
Task: "Integration test TestAppAssertion in tests/integration/app_assertion_test.go"

# Model-level work for User Story 1 together:
Task: "Add CreateAppBotUser to models/user/user_system.go"
Task: "Add DeriveSlug/ValidateAppName/IsAppNameOrSlugTaken to models/app/app.go"
Task: "Add key queries to models/app/key.go"

# Independent hardening for User Story 1 together:
Task: "Refuse app bots in PAT, SSH/GPG key and admin edit paths"
Task: "Filter bots out of seat-like user counts in models/user/user.go"
Task: "Hide app-linked OAuth2 applications in models/auth/oauth2_list.go"
Task: "Add app web forms in services/forms/app_form.go"
```

## Parallel Example: User Story 3

```bash
Task: "Extend models/perm/access/repo_permission_test.go with installation-token cases"
Task: "Integration test TestAppInstallationToken in tests/integration/app_token_test.go"
Task: "Add token queries to models/app/token.go"
Task: "Register cleanup_expired_app_tokens cron in services/cron/tasks_basic.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: run `TestVerifyAppAssertion` and `TestAppAssertion` and quickstart.md Scenario 1
5. Demo: an app identity that can authenticate as itself

US1 alone grants no repository access. The first release that gives users value is **US1 + US2 + US3 + US4**: all P1 stories, including the suspension safety net that spec.md calls a launch blocker. Do not ship US3 without US4.

### Incremental Delivery

1. Setup + Foundational → schema and types ready
2. US1 → app identity
3. US2 → installations
4. US3 → installation tokens (machine users can be retired)
5. US4 → suspend/uninstall → **releasable P1 set**
6. US5 → event stream; US6 → user-to-server; US7 → manifests (any order after US3)
7. US8 → safe permission evolution; US9 → branch protection and statuses
8. Polish

### Parallel Team Strategy

1. The team completes Setup + Foundational together.
2. Developer A: US1 → US3. Developer B: US2 → US4. (US3 needs T043 from B, which is early in US2.)
3. After the P1 set: A on US5, B on US6, C on US7. Then US8 and US9.

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Each user story should be independently completable and testable
- Verify tests fail before implementing
- Commit after each task or logical group (Conventional Commits, `Assisted-by` trailer per AGENTS.md)
- Stop at any checkpoint to validate story independently
- Write almost no code comments. Use them only for the "why" of the non-obvious, such as the MSSQL key-limit race (research.md R21)
