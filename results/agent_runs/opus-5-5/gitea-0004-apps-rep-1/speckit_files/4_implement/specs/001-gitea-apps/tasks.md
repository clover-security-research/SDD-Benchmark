---

description: "Task list for Gitea Apps — installable integrations with their own identity"
---

# Tasks: Gitea Apps — installable integrations with their own identity

**Input**: Design documents from `/specs/001-gitea-apps/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. quickstart.md names the unit, integration, migration and e2e tests that validate this feature, and the repository rules (`AGENTS.md`, `docs/testing.md`) require tests for every behavior change. Keep them few and fast: extend one integration test per story, unit tests where logic is isolated, integration tests under 2 s, the single e2e test under 4 s.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

**Citations**: Field constraints are canonical in [data-model.md](data-model.md). Tasks cite them as `data-model.md Entity.Field`, with these entity names for the data-model sections: `App` (App), `AppKey` (App key), `Installation` (Installation), `InstallationRepo` (Installation repository), `InstallationToken` (Installation token), `ManifestDraft` (Manifest draft), `ManifestCode` (Manifest code), `InstallationRequest` (Installation request), and `Webhook`, `Notification`, `Issue`, `Comment`, `Release`, `Review` for the "Changes to existing tables" rows.

**Before coding**: Read `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/testing.md` and `docs/development.md` (AGENTS.md). New `.go` files carry a 2026 copyright header. Run `make fmt` after Go edits and lint what changed.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1–US9)

## Path Conventions

Existing Gitea monolith, paths from the repository root: `models/`, `modules/`, `services/`, `routers/`, `templates/`, `web_src/`, `modelmigration/`, `tests/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration and package skeletons that every later task builds on

- [X] T001 Add the `[apps]` settings section (`ENABLED`, `ALLOW_USER_APPS`, `INSTALLATION_TOKEN_EXPIRATION` clamped to 1h with a warning, `USER_TOKEN_EXPIRATION`, `MAX_APPS_PER_OWNER`, `LOGO_MAX_SIZE`) per contracts/configuration.md, loaded from `loadCommonSettingsFrom` in modules/setting/apps.go and modules/setting/setting.go
- [X] T002 [P] Document the `[apps]` section with the defaults and comments from contracts/configuration.md in custom/conf/app.example.ini
- [X] T003 [P] Create the `models/app` package with `main_test.go` (`unittest.MainTest`) in models/app/main_test.go and the error types (`ErrAppNotExist`, `ErrAppSlugAlreadyExist`, `ErrAppLimitReached`, `ErrAppKeyLimitReached`, `ErrInstallationNotExist`, `ErrInstallationAlreadyExist`, `ErrAppNotInstallable`) in models/app/error.go
- [X] T004 [P] Create the API structs `App`, `AppInstallation`, `InstallationToken`, `AppManifestConversion`, `CreateInstallationTokenOption`, `CreateInstallationOption`, `EditInstallationOption` and `ViaApp` per contracts/rest-api.md in modules/structs/app.go

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Permission types, tables, migrations, bot accounts and audit actions needed by every story

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Implement `PermissionLevel`, `PermissionCategory`, `Permissions` (`Min`, `IsSubset`, `Increases`, `Reductions`, `ToAccessTokenScope`, `UnitModes`), `Events` with the per-event required permission from contracts/webhook-events.md, and `RepositorySelection`, per data-model.md "Shared value types" and the mapping table in research.md R2, in models/app/permission.go
- [X] T006 [P] Unit test `TestAppPermissions` covering `Min`, `IsSubset`, `Increases`/`Reductions`, metadata fixed at read, organization_members capped at read, and the scope/unit mapping in models/app/permission_test.go
- [X] T007 Define the `App` XORM struct with fields and constraints from data-model.md `App.ID`, `App.OwnerID`, `App.BotUserID`, `App.OAuth2ApplicationID`, `App.WebhookID`, `App.Slug`, `App.Name`, `App.HomepageURL`, `App.Logo`, `App.LogoURL`, `App.Permissions`, `App.Events`, `App.IsPublic`, `App.IsSuspended`, plus getters (`GetAppByID`, `GetAppBySlug`, `GetAppByBotUserID`, `CountAppsByOwner`, `FindApps`), registered with `db.RegisterModel` in models/app/app.go
- [X] T008 [P] Define the `AppKey` struct and queries (`FindAppKeys`, `CountAppKeys`, `GetAppKeyByFingerprint` scoped to one app, `DeleteAppKey`) with data-model.md `AppKey.AppID`, `AppKey.Fingerprint`, `AppKey.PublicKeyPEM`, `AppKey.LastUsedUnix` in models/app/key.go
- [X] T009 [P] Define the `Installation` struct, its state helpers (`IsSuspended`, `IsActive` per the data-model.md "Active" definition) and queries (`GetInstallationByID`, `GetInstallationByAppAndAccount`, `FindInstallations` by app or account, `FindActiveInstallationsForRepo`) with data-model.md `Installation.AppID`, `Installation.AccountID`, `Installation.RepositorySelection`, `Installation.Permissions`, `Installation.Events`, `Installation.InstallerID`, `Installation.SuspendedUnix` in models/app/installation.go
- [X] T010 [P] Define the `InstallationRepo` struct and helpers (`AddInstallationRepos`, `RemoveInstallationRepos`, `GetInstallationRepoIDs`, `IsRepoCovered`, `DeleteInstallationReposByRepoID`) with data-model.md `InstallationRepo.InstallationID`, `InstallationRepo.RepoID` in models/app/installation_repo.go
- [X] T011 [P] Define the `InstallationToken` struct with hashing/lookup helpers mirroring models/auth/access_token.go (`NewInstallationToken` returning `gta_` + 40 hex, `GetInstallationTokenByToken`, `DeleteInstallationToken`, `DeleteExpiredInstallationTokens`) with data-model.md `InstallationToken.TokenHash`, `InstallationToken.TokenSalt`, `InstallationToken.TokenLastEight`, `InstallationToken.Permissions`, `InstallationToken.RepoIDs`, `InstallationToken.ExpiresUnix` in models/app/token.go
- [X] T012 [P] Define `ManifestDraft` and `ManifestCode` structs with create/get/delete-expired helpers and the single-use exchange (`DELETE ... WHERE code_hash=? AND expires_unix>?` with affected-rows check) with data-model.md `ManifestDraft.UUID`, `ManifestDraft.OwnerName`, `ManifestDraft.Manifest`, `ManifestDraft.State`, `ManifestDraft.LogoData`, `ManifestDraft.CreatedUnix`, `ManifestCode.AppID`, `ManifestCode.CodeHash`, `ManifestCode.EncryptedPrivateKey`, `ManifestCode.EncryptedClientSecret`, `ManifestCode.EncryptedWebhookSecret`, `ManifestCode.ExpiresUnix` in models/app/manifest.go
- [X] T013 [P] Define the `InstallationRequest` struct with create (idempotent), list by account, delete by repo/app helpers with data-model.md `InstallationRequest.AppID`, `InstallationRequest.RepoID`, `InstallationRequest.RequesterID` in models/app/request.go
- [X] T014 [P] Add the `AppID` column to the webhook model per data-model.md `Webhook.AppID` and add `app_id = 0` to every default/system hook query (`GetDefaultWebhooks`, `GetSystemWebhooks`, `GetSystemOrDefaultWebhooks`, admin lists, `CopyDefaultWebhooksToRepo`) per research.md R9 in models/webhook/webhook.go and models/webhook/webhook_system.go
- [X] T015 [P] Unit test `TestGetDefaultWebhooksExcludesApps` (an app hook row with `repo_id=0, owner_id=0, app_id>0` is excluded) in models/webhook/webhook_system_test.go
- [X] T016 [P] Add `NotificationSourceApp` and the `AppID` column per data-model.md `Notification.AppID` in models/activities/notification.go
- [X] T017 [P] Add the `ViaAppID` column per data-model.md `Issue.ViaAppID`, `Comment.ViaAppID`, `Release.ViaAppID`, `Review.ViaAppID` in models/issues/issue.go, models/issues/comment.go, models/issues/review.go and models/repo/release.go
- [X] T018 Write migration 370 "Add Gitea Apps tables and columns" creating `app`, `app_key`, `app_installation`, `app_installation_repo`, `app_installation_token`, `app_manifest_draft`, `app_manifest_code`, `app_installation_request` and adding `webhook.app_id`, `notification.app_id`, `issue/comment/release/review.via_app_id` (cross-DB, `SyncAllTables`-safe indexes, frozen struct copies) in modelmigration/v29/v370.go and register it in modelmigration/migrations.go
- [X] T019 [P] Migration test for v370 (tables exist, new columns default 0) in modelmigration/v29/v370_test.go
- [X] T020 [P] Add test fixtures for one public app, one private app, keys, an organization installation with selected repositories and its bot user in models/fixtures/app.yml, models/fixtures/app_key.yml, models/fixtures/app_installation.yml, models/fixtures/app_installation_repo.yml and models/fixtures/user.yml — *Decision: `models/fixtures/user.yml` forbids new fixture data ("test case should prepare their own test data"), so tests create apps, keys, installations and bots through the services instead of YAML fixtures*
- [X] T021 Add `user_model.IsAppBot(ctx, u)` (lookup by `app.bot_user_id`) and guards that refuse personal access tokens, SSH/GPG keys, password set, rename, type change, web/SSH sign-in and team/org membership for app bots per research.md R6 in models/user/user.go, services/user/user.go, services/user/update.go, services/org/team.go, services/org/user.go, routers/web/user/setting/applications.go, routers/web/user/setting/keys.go and services/auth/source/db/authenticate.go
- [X] T022 [P] Add the `app:*` audit actions listed in data-model.md "Audit actions" with scopes from research.md R15 (no secrets, keys or tokens in payloads) in models/audit/action.go and the recording helpers in services/audit/app.go
- [X] T023 [P] Add a middleware `RequireAppsEnabled` returning 404 when `setting.Apps.Enabled` is false, for use on all app web and API routes, in services/context/apps.go

**Checkpoint**: Foundation ready — user story implementation can now begin

---

## Phase 3: User Story 1 - Register an app and give it a key (Priority: P1) 🎯 MVP

**Goal**: Users and organization owners register apps with a bot account, see App ID and client credentials, upload a logo and generate up to two keys whose private part is shown once.

**Independent Test**: Register an app, verify the bot account exists and cannot sign in, generate a key, verify the private key is offered exactly once and the fingerprint is listed; a third key and an over-limit app are refused.

### Tests for User Story 1

- [X] T024 [P] [US1] Integration test `TestAppRegistration` covering acceptance scenarios US1-1…7 (create as user and as org owner, refusal for non-owner member, slug clash, per-owner limit, `ALLOW_USER_APPS=false`, bot sign-in refused, key PEM returned once, third key refused) in tests/integration/app_registration_test.go

### Implementation for User Story 1

- [X] T025 [US1] Implement `app_service.CreateApp` in one `db.WithTx`: authorize doer (user or org owner), check `ALLOW_USER_APPS` and the per-owner limit (data-model.md `App.OwnerID`), derive and validate the slug (data-model.md `App.Slug`, `App.Name`), check webhook and callback hosts with `egress.NewWebhookPolicy().CheckHost` (FR-007), check each event's required permission (data-model.md `App.Events`, `App.Permissions`), create the bot user (research.md R6, data-model.md `App.BotUserID`), the OAuth2 application (data-model.md `App.OAuth2ApplicationID`) and the hidden webhook row (data-model.md `App.WebhookID`, `Webhook.AppID`), then record `app:create` in services/app/app.go
- [X] T026 [US1] Implement `app_service.UpdateApp` (edit fields, webhook URL/secret/active, callback addresses, visibility; record `app:update` with changed field names) and `RegenerateClientSecret` in services/app/app.go
- [X] T027 [US1] Implement `app_service.DeleteApp` removing installations, tokens, manifest codes/drafts, requests, OAuth2 application with grants, webhook row with hook tasks, logo, and the bot user via `user_service.DeleteUser` (purge=false) per research.md R16, recording `app:delete`, in services/app/app.go
- [X] T028 [P] [US1] Implement key generation (RSA 3072, PKCS#1 PEM returned once, fingerprint `SHA256:<base64>` of DER public key) with the two-key limit checked in a transaction per data-model.md `AppKey.AppID`, `AppKey.Fingerprint`, and key deletion, recording `app:key:add`/`app:key:remove`, in services/app/key.go
- [X] T029 [P] [US1] Implement logo upload (size limit `LOGO_MAX_SIZE`, image sniffing, resize to 256×256 with `modules/avatar`, store in `storage.Avatars`) and `App.LogoLink()` falling back to an identicon per data-model.md `App.Logo` in services/app/logo.go and models/app/app.go
- [X] T030 [US1] Add forms `NewAppForm`/`EditAppForm` with the permission matrix and events in services/forms/app_form.go
- [X] T031 [US1] Add shared app settings handlers (list, new, create, general/edit, regenerate secret, keys list/generate/download-once/delete, delete app) with owner authorization (FR-008) in routers/web/shared/app/settings.go, wired for users in routers/web/user/setting/apps.go and for organizations in routers/web/org/setting_apps.go
- [X] T032 [US1] Register routes `/user/settings/apps…` and `/org/{org}/settings/apps…` per contracts/web-ui.md behind `RequireAppsEnabled` in routers/web/web.go
- [X] T033 [P] [US1] Create templates for the app list, new/edit form with permission matrix and events, general page with App ID and client credentials, and keys page in templates/shared/app/list.tmpl, templates/shared/app/form.tmpl, templates/shared/app/permissions.tmpl, templates/shared/app/general.tmpl, templates/shared/app/keys.tmpl, and include them from templates/user/settings/apps.tmpl and templates/org/settings/apps.tmpl plus the settings navbars templates/user/settings/navbar.tmpl and templates/org/settings/navbar.tmpl
- [X] T034 [P] [US1] Add a small script that disables event checkboxes whose required permission is `none` in web_src/js/features/app-permissions.ts and initialize it from web_src/js/index.ts
- [X] T035 [P] [US1] Add `settings.apps.*` locale strings for registration, keys and errors in options/locale/locale_en-US.json

**Checkpoint**: Apps can be registered with keys; MVP for app developers

---

## Phase 4: User Story 2 - Install an app on selected repositories (Priority: P1)

**Goal**: Account owners install public apps (or their own private apps) on all or selected repositories through UI, API and direct links, manage the selection, and repository admins can see covering installations and request apps.

**Independent Test**: Install a public app on an organization with two selected repositories; the installation lists exactly those, a covered repository's settings show the app, an uncovered one does not.

### Tests for User Story 2

- [X] T036 [P] [US2] Integration test `TestAppInstallation` covering US2-1…7 (selected install + redirect with installation id, all-repos covers new repo, private app refused via UI and API, non-owner refused, reinstall goes to existing installation/409, request notifies owners, selection removal) in tests/integration/app_installation_test.go

### Implementation for User Story 2

- [X] T037 [US2] Implement `app_service.Install` as the single entry point for UI, API and links: installability (data-model.md `App.IsPublic`, `App.OwnerID`), doer must own the account, one installation per account (data-model.md `Installation.AppID`, `Installation.AccountID`), copy app permissions/events as accepted values (data-model.md `Installation.Permissions`, `Installation.Events`), store selection (data-model.md `Installation.RepositorySelection`, `InstallationRepo.RepoID`, adding only repositories owned by the account), remove satisfied installation requests, record `app:installation:create` in services/app/installation.go
- [X] T038 [US2] Implement `app_service.UpdateSelection` (switch all/selected, add/remove repositories owned by the account; record `app:installation:repositories` with counts and names) in services/app/installation.go
- [X] T039 [US2] Implement `app_service.RequestApp` (repository admin; data-model.md `InstallationRequest.AppID`, `InstallationRequest.RepoID`) creating an in-app notification for account owners with `NotificationSourceApp` (data-model.md `Notification.AppID`) and an email in services/app/request.go, services/mailer/mail_app.go and templates/mail/user/app_installation_requested.tmpl
- [X] T040 [US2] Remove `app_installation_repo` rows on repository delete and transfer in the same transaction (research.md R16) in services/repository/delete.go and services/repository/transfer.go
- [X] T041 [P] [US2] Add the explore directory of public apps (install counts hidden except for owner and site admins) in routers/web/explore/apps.go and templates/explore/apps.tmpl, plus the explore navbar entry in templates/explore/navbar.tmpl
- [X] T042 [US2] Add the app page `/apps/{slug}` and install flow `/apps/{slug}/installations/new` (account picker with disabled non-installable accounts and reasons, plain-language permissions/events, All/Selected with the existing repository search dropdown, redirect to existing installation, redirect to the first callback address with `installation_id` and `setup_action=install`) in routers/web/app/app.go, routers/web/app/install.go, templates/app/view.tmpl and templates/app/install.tmpl
- [X] T043 [US2] Add installation management pages (list, detail with permissions/events, repository selection editing, pending requests, uninstall placeholder hooked up in US4) for users and organizations in routers/web/shared/app/installations.go, routers/web/user/setting/installations.go, routers/web/org/setting_installations.go, templates/shared/app/installations.tmpl and templates/shared/app/installation.tmpl
- [X] T044 [US2] Add the repository settings page listing covering installations with **Request app** in routers/web/repo/setting/apps.go and templates/repo/settings/apps.tmpl, plus the entry in templates/repo/settings/navbar.tmpl
- [X] T045 [US2] Register web routes `/explore/apps`, `/apps/{slug}`, `/apps/{slug}/installations/new`, `.../settings/installations…`, `/{owner}/{repo}/settings/apps` per contracts/web-ui.md behind `RequireAppsEnabled` in routers/web/web.go
- [X] T046 [P] [US2] Add API handlers `GET /apps/{app_slug}`, `GET|POST /user/installations`, `GET|POST /orgs/{org}/installations`, `PATCH` on both, `PUT|DELETE /user/installations/{id}/repositories/{repository_id}`, `GET /repos/{owner}/{repo}/installations` with the token scopes and refusal of installation/user-to-server tokens per contracts/rest-api.md in routers/api/v1/app/installations.go and routers/api/v1/app/apps.go, with `ToApp`/`ToAppInstallation` converters in services/convert/app.go
- [X] T047 [US2] Register these API routes behind `RequireAppsEnabled` in routers/api/v1/api.go and add swagger responses/parameters in routers/api/v1/swagger/app.go and routers/api/v1/swagger/options.go
- [X] T048 [P] [US2] Add `apps.*` and `settings.installations.*` locale strings (permission and event descriptions in plain language) in options/locale/locale_en-US.json

**Checkpoint**: Apps can be installed and their reach is visible to owners and repository admins

---

## Phase 5: User Story 3 - App obtains short-lived installation tokens and acts as its bot (Priority: P1)

**Goal**: Apps authenticate with an RS256 assertion, list their installations, obtain one-hour `gta_` tokens and use them on REST, Git over HTTP, LFS and packages as `<slug>[bot]`, limited to covered repositories and permissions.

**Independent Test**: With an app, key and an installation on two repositories, obtain a token, push to a covered repository, fail to read an uncovered private repository, and fail any action beyond the granted permission.

### Tests for User Story 3

- [X] T049 [P] [US3] Unit test `TestAppAssertion` (valid; wrong app key; non-RS256 alg; expired; `iat` > now+60 s; lifetime > 600 s; deleted key; `kid` mismatch; app suspended; apps disabled) in services/auth/app_assertion_test.go
- [X] T050 [P] [US3] Unit test `TestGetAppInstallationTokenRepoPermission` (min of token/installation/app permissions; uncovered, transferred and other-account repos get no access; `AccessMode` never admin) in models/perm/access/repo_permission_app_test.go
- [X] T051 [P] [US3] Integration test `TestAppInstallationToken` covering US3-1…10 (own installations only, narrowing, 422 on over-request, assertion rejected elsewhere and token rejected on `/app`, expiry, revoke, Git push as bot, uncovered repo refused, account endpoints 403) in tests/integration/app_token_test.go

### Implementation for User Story 3

- [X] T052 [US3] Implement the `AppAssertion` auth method (RS256 only via `jwt.WithValidMethods`, `iss` as App ID or client ID, keys of that app only, optional `kid`, claim checks per contracts/app-authentication.md, update data-model.md `AppKey.LastUsedUnix` at most once per minute, generic 401 message with details in the trace log) in services/auth/app_assertion.go
- [X] T053 [US3] Add `extDoerAppInstallation{TokenID}` and `extDoerAppUser{GrantID, AppID}` kinds with encode/decode and `GetDoerTokenScope` returning the derived scope per data-model.md "ExtDoerData kinds" in models/user/user_extdata.go, and decode both in `GetDoerPermissionUser` in models/user/user_system.go
- [X] T054 [US3] Implement `getAppInstallationTokenRepoPermission` (re-read token and installation each request; repositories = data-model.md `InstallationToken.RepoIDs` ∩ current selection ∩ owned by data-model.md `Installation.AccountID`; permission = min of `InstallationToken.Permissions`, `Installation.Permissions`, `App.Permissions` mapped via `UnitModes`; inactive installation ⇒ no access) and dispatch it from `GetDoerRepoPermission` in models/perm/access/repo_permission.go
- [X] T055 [US3] Implement `app_service.CreateInstallationToken` (active installation of the requesting app only; narrowing by `repositories`/`repository_ids`/`permissions`, refused with 422 when exceeding rather than trimmed; expiry per data-model.md `InstallationToken.ExpiresUnix`; record `app:installation:token:create` with installation, repository count and permissions) in services/app/token.go
- [X] T056 [US3] Implement `gta_` token verification returning the bot user with `extDoerAppInstallation`, rejecting expired tokens and inactive installations, and hook it into `Basic.VerifyAuthToken` (incl. `x-access-token:<t>`) and `OAuth2.userFromToken` before other lookups, ignoring JWTs whose `iss` is not the instance, in services/auth/app_token.go, services/auth/basic.go and services/auth/oauth2.go
- [X] T057 [US3] Make Git over HTTP and LFS accept installation tokens through the same verification in routers/web/repo/githttp.go and services/lfs/server.go (only where they do not already use the shared auth group)
- [X] T058 [US3] Implement package access for app bots per research.md R3 (owner-wide only for `all` installations; `selected` installations reach only packages linked to covered repositories and cannot create packages) in `determineAccessMode` in services/context/package.go
- [X] T059 [US3] Add app-identity API handlers `GET /app`, `GET /app/installations`, `GET /app/installations/{installation_id}`, `POST /app/installations/{installation_id}/access_tokens` (404 for other apps' installations, 403 if suspended) and installation-token handlers `GET /installation/repositories`, `DELETE /installation/token` in routers/api/v1/app/app.go and routers/api/v1/app/installation_token.go
- [X] T060 [US3] Register the `/app` group with only the `AppAssertion` method and the `/installation` group in routers/api/v1/api.go, make the other API auth methods ignore app assertions, and add swagger definitions in routers/api/v1/swagger/app.go

**Checkpoint**: Apps can act as their bot with short-lived, repository-limited tokens

---

## Phase 6: User Story 4 - Suspend or uninstall to stop an app at once (Priority: P1)

**Goal**: Account owners suspend, unsuspend and uninstall installations; site administrators suspend apps instance-wide; all take effect on the next request.

**Independent Test**: Issue a token, suspend the installation, the same token is refused and no new token is issued; unsuspend, new tokens work again.

### Tests for User Story 4

- [X] T061 [P] [US4] Integration test `TestAppSuspend` covering US4-1…4 (suspend refuses existing token and new tokens, unsuspend restores, uninstall kills tokens, instance-wide suspension refuses assertions and tokens) in tests/integration/app_suspend_test.go

### Implementation for User Story 4

- [X] T062 [US4] Implement `app_service.SuspendInstallation`/`UnsuspendInstallation` (data-model.md `Installation.SuspendedUnix`, `Installation.SuspendedByID`; record `app:installation:suspend`/`unsuspend`) and `Uninstall` (delete installation, repos and tokens; record `app:installation:delete`) in services/app/installation.go
- [X] T063 [US4] Implement `app_service.SuspendApp`/`UnsuspendApp` for site administrators (data-model.md `App.IsSuspended`, `App.SuspendedByID`, `App.SuspendedUnix`; record `app:suspend`/`app:unsuspend`) in services/app/app.go
- [X] T064 [US4] Add suspend/unsuspend/uninstall buttons to the installation page handlers and template in routers/web/shared/app/installations.go and templates/shared/app/installation.tmpl
- [X] T065 [US4] Add API handlers `PUT|DELETE .../installations/{id}/suspended` and `DELETE /user/installations/{id}`, `DELETE /orgs/{org}/installations/{id}` in routers/api/v1/app/installations.go and register them in routers/api/v1/api.go
- [X] T066 [P] [US4] Add the site administration apps page (list, installation counts, suspend/unsuspend) in routers/web/admin/apps.go, templates/admin/app/list.tmpl and templates/admin/navbar.tmpl, routes in routers/web/web.go
- [X] T067 [P] [US4] Add API handlers `GET /admin/apps` and `PUT|DELETE /admin/apps/{app_slug}/suspended` in routers/api/v1/admin/apps.go and register them in routers/api/v1/api.go
- [X] T068 [P] [US4] Add `admin.apps.*` and suspension locale strings in options/locale/locale_en-US.json

**Checkpoint**: All P1 stories complete — apps can be registered, installed, used and stopped

---

## Phase 7: User Story 5 - One event stream for all installations (Priority: P2)

**Goal**: One subscription per app delivers signed events from every covered repository of active installations, plus lifecycle events, with delivery history and redelivery.

**Independent Test**: App subscribed to push installed on repository A only; push to A and uncovered C; exactly one signed delivery for A with the installation, visible and redeliverable.

### Tests for User Story 5

- [X] T069 [P] [US5] Integration test `TestAppEvents` covering US5-1…6 (delivery with installation object and signature, nothing for uncovered repo or unsubscribed event, lifecycle events, delivery history and redelivery, blocked host refused) in tests/integration/app_events_test.go

### Implementation for User Story 5

- [X] T070 [US5] Add `HookEventInstallation`, `HookEventInstallationRepositories` and `HookEventMember` event types in modules/webhook/type.go and the `installation` payload field plus `InstallationPayload`/`InstallationRepositoriesPayload`/`MemberPayload` in modules/structs/hook.go
- [X] T071 [US5] Add the app fan-out step to `PrepareWebhooks`: active installations on the repository owner covering the repository, event in accepted events (data-model.md `Installation.Events`) and required permission in accepted permissions (data-model.md `Installation.Permissions`), app not suspended, webhook active; one `hook_task` per installation with the `installation` object, in services/webhook/webhook.go and services/app/events.go
- [X] T072 [US5] Send `installation` (`created`, `deleted`, `suspend`, `unsuspend`, `new_permissions_accepted`) and `installation_repositories` (`added`, `removed`) lifecycle deliveries from install, uninstall, suspend/unsuspend and selection changes regardless of subscriptions in services/app/events.go and services/app/installation.go
- [X] T073 [US5] Add notifier methods for collaborator added/removed and team membership added/removed and emit `member` events (organization-level only to installations with `organization_members: read`, no repository names) in services/notify/notifier.go, services/notify/notify.go, services/webhook/notifier.go, services/repository/collaboration.go and services/org/team.go
- [X] T074 [US5] Add the app **Advanced** page with recent deliveries (reusing templates/repo/settings/webhook/history.tmpl), redelivery and the delete-app danger zone in routers/web/shared/app/settings.go and templates/shared/app/advanced.tmpl, routes in routers/web/web.go
- [X] T075 [P] [US5] Add locale strings for deliveries and lifecycle events in options/locale/locale_en-US.json

**Checkpoint**: Event-driven apps work across all installations

---

## Phase 8: User Story 6 - App acts on behalf of a signed-in user (Priority: P2)

**Goal**: Users authorize an app through the existing OAuth2 flow; tokens reach only covered repositories with permission = min(user, installation), and created content shows "via <app>".

**Independent Test**: User with read on A and write on B (both covered, *releases: write*); the token creates a release in B with the badge and is refused in A.

### Tests for User Story 6

- [X] T076 [P] [US6] Integration test `TestAppUserToServer` covering US6-1…6 (consent names app and owner, uncovered repo refused, read-only user cannot write, release in B shows via badge, revoke and lost access refused at once, 8 h expiry and refresh) in tests/integration/app_user_to_server_test.go

### Implementation for User Story 6

- [X] T077 [US6] Use `USER_TOKEN_EXPIRATION` for access tokens and a fixed 30-day refresh for grants whose application belongs to an app (data-model.md `App.OAuth2ApplicationID`) in services/oauth2_provider/access_token.go and services/oauth2_provider/token.go
- [X] T078 [US6] Show the app consent variant ("<app> by <owner> wants to act on your behalf") in routers/web/auth/oauth2_provider.go and templates/user/auth/grant.tmpl
- [X] T079 [US6] Attach `extDoerAppUser{GrantID, AppID}` to the doer when the OAuth2 token's grant belongs to an app, and set the derived scope, in services/oauth2_provider/access_token.go (`GetOAuthAccessTokenScopeAndUserID`) and services/auth/oauth2.go
- [X] T080 [US6] Dispatch `extDoerAppUser` in `GetDoerRepoPermission` to `GetIndividualUserRepoPermission` intersected with the active installation on the repository owner (no installation or uncovered repository ⇒ no access; grant revoked ⇒ no access) in models/perm/access/repo_permission.go
- [X] T081 [US6] Set `ViaAppID` from the doer's `extDoerAppUser` when creating issues, comments, reviews and releases (data-model.md `Issue.ViaAppID`, `Comment.ViaAppID`, `Review.ViaAppID`, `Release.ViaAppID`) in services/issue/issue.go, services/issue/comments.go, services/pull/review.go and services/release/release.go, and make the bot the committer for API commits by user-to-server tokens (research.md R8) in services/repository/files/update.go
- [X] T082 [US6] Render the `via <app>` badge linking to `/apps/{slug}` in issue, comment, review and release headers in templates/repo/issue/view_content/comments.tmpl, templates/repo/issue/view_content.tmpl and templates/repo/release/list.tmpl, and add `via_app` to the API converters in services/convert/issue.go, services/convert/issue_comment.go, services/convert/pull_review.go and services/convert/release.go
- [X] T083 [P] [US6] Show app name and logo for app grants in the authorized applications list in templates/user/settings/grants_oauth2.tmpl and routers/web/user/setting/applications.go
- [X] T084 [P] [US6] Add consent and badge locale strings in options/locale/locale_en-US.json

**Checkpoint**: Apps can act for users without exceeding either party's permissions

---

## Phase 9: User Story 7 - Create an app from a manifest in one step (Priority: P3)

**Goal**: A third-party page posts a manifest; the user confirms on Gitea; the app and first key are created and credentials are exchanged once for a code.

**Independent Test**: Post a valid manifest, confirm, follow the redirect, exchange the code once successfully and a second time unsuccessfully.

### Tests for User Story 7

- [X] T085 [P] [US7] Integration test `TestAppManifest` covering US7-1…7 (nothing created before confirm, confirmation fields and redirect host, single-use 10-minute code, per-field problems with received value, logo fetched and served from Gitea via a local test server, blocked host/redirects/non-image rejected without body, non-owner org refused) in tests/integration/app_manifest_test.go

### Implementation for User Story 7

- [X] T086 [US7] Implement the logo fetcher (egress `NewSecurityPolicy("app-logo")` transport, `CheckRedirect` ≤ 5 hops with host re-check, 10 s timeout, `LOGO_MAX_SIZE` limit, image sniffing, 256×256 resize; errors carry status, content type and reason only) per research.md R12 in services/app/logo.go, and use it when an owner sets a logo address in settings (data-model.md `App.LogoURL`)
- [X] T087 [US7] Implement manifest parsing and field validation per contracts/manifest.md (data-model.md `ManifestDraft.Manifest`, `App.Name`, `App.HomepageURL`, `App.Permissions`, `App.Events`) returning per-field problems with received values in services/app/manifest.go
- [X] T088 [US7] Implement session-less draft storage (data-model.md `ManifestDraft.UUID`, `ManifestDraft.State`, `ManifestDraft.LogoData`, `ManifestDraft.CreatedUnix`) and `ConfirmManifest` creating the app and first key via `CreateApp`, storing the code (data-model.md `ManifestCode.CodeHash`, `ManifestCode.EncryptedPrivateKey`, `ManifestCode.EncryptedClientSecret`, `ManifestCode.EncryptedWebhookSecret`, `ManifestCode.ExpiresUnix`), deleting the draft, and `ConvertManifestCode` (single-use exchange) in services/app/manifest.go
- [X] T089 [US7] Add manifest handlers: cross-site `POST .../settings/apps/manifest` without session (cross-origin protection disabled for this route only, 303 to the draft), `GET .../manifest/{uuid}` confirmation (sign-in and org ownership), `POST .../manifest/{uuid}` confirm with normal protection, redirect to `redirect_url?code=&state=` in routers/web/shared/app/manifest.go, routes in routers/web/web.go
- [X] T090 [US7] Create the confirmation template showing fields, logo from Gitea, permissions, events, visibility, owning account, redirect host, per-field problems, and a disabled **Create** while problems exist in templates/app/manifest_confirm.tmpl
- [X] T091 [US7] Add `POST /app-manifests/{code}/conversions` (no auth, 201 or 404) in routers/api/v1/app/manifest.go, registered in routers/api/v1/api.go with swagger in routers/api/v1/swagger/app.go
- [X] T092 [P] [US7] Add manifest and logo error locale strings in options/locale/locale_en-US.json

**Checkpoint**: Apps can be created in one confirmation click

---

## Phase 10: User Story 8 - Evolve an app safely (Priority: P3)

**Goal**: Permission/event increases wait for per-installation acceptance with notifications; reductions apply at once; making an app private hides it from new installs.

**Independent Test**: Raise a permission; existing installations' new tokens lack it; accept on one installation; new tokens there carry it.

### Tests for User Story 8

- [X] T093 [P] [US8] Integration test `TestAppPermissionChange` covering US8-1…4 (notification and email on increase, tokens keep old permissions until accept, accept applies, reduction breaks an existing token at once, private app not installable elsewhere while existing installations keep working) in tests/integration/app_permission_change_test.go

### Implementation for User Story 8

- [X] T094 [US8] In `UpdateApp`, compute increases and reductions against each installation (data-model.md `App.Permissions`, `App.Events`, `Installation.Permissions`, `Installation.Events`); apply reductions to all installations in the same transaction; on increases notify account owners in-app (`NotificationSourceApp`, data-model.md `Notification.AppID`) and by email in services/app/app.go and services/app/notify.go
- [X] T095 [US8] Implement `app_service.AcceptPermissions` (copy app permissions/events to the installation, record `app:installation:permissions:accept`, send `installation.new_permissions_accepted`) in services/app/installation.go
- [X] T096 [US8] Mark changed lines **Updated** with an **Accept** button on the installation page and set `has_pending_changes` in the API converter in templates/shared/app/installation.tmpl, routers/web/shared/app/installations.go and services/convert/app.go
- [X] T097 [US8] Add `POST .../installations/{id}/accept` API handlers in routers/api/v1/app/installations.go and register them in routers/api/v1/api.go
- [X] T098 [P] [US8] Add the permission-change email in services/mailer/mail_app.go and templates/mail/user/app_permissions_changed.tmpl, and render `NotificationSourceApp` entries in templates/user/notification/notification_div.tmpl
- [X] T099 [P] [US8] Add permission-change locale strings in options/locale/locale_en-US.json

**Checkpoint**: Apps can grow without bypassing owner review

---

## Phase 11: User Story 9 - Allow app bots in branch protection and required checks (Priority: P3)

**Goal**: Repository admins add bots of covering installations to push/merge/bypass allowlists; app commit statuses can be required checks.

**Independent Test**: Install an app, add its bot to a branch push allowlist, push with an installation token to the protected branch.

### Tests for User Story 9

- [X] T100 [P] [US9] Integration test `TestAppBranchProtection` (bot offered and accepted for a covered repo, refused for an uncovered repo, push to protected branch with token succeeds, posted status usable as required check) in tests/integration/app_branch_protection_test.go

### Implementation for User Story 9

- [X] T101 [US9] Accept bot users of active installations covering the repository in push, merge and bypass allowlist validation, and reject other app bots, in models/git/protected_branch.go and services/repository/branch.go (or the protected-branch update service it uses)
- [X] T102 [US9] Offer covering app bots in the branch-protection user pickers in routers/web/repo/setting/protected_branch.go and templates/repo/settings/protected_branch.tmpl
- [X] T103 [US9] Verify commit statuses posted with installation tokens (*commit_statuses: write*) pass `tokenRequiresScopes` and the status permission check, fixing the scope/permission mapping where they do not, in routers/api/v1/repo/status.go and models/app/permission.go — *Decision: `commit_statuses` is no repository unit, so posting with an installation token needs `commit_statuses: write` (token scope) plus `contents: read` to see the repository; the code write requirement is skipped for installation tokens only*

**Checkpoint**: All user stories are independently functional

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Metrics, cleanup, docs and full-flow validation

- [X] T104 [P] Add gauges `gitea_apps`, `gitea_app_installations_active` and the counter `gitea_app_installation_tokens_issued_total` in modules/metrics/collector.go, and show tokens/hour and app delivery success rate on the admin apps page in routers/web/admin/apps.go and templates/admin/app/list.tmpl (FR-046)
- [X] T105 [P] Add the hourly `cleanup_apps` cron task removing expired installation tokens, manifest codes and drafts (data-model.md `InstallationToken.ExpiresUnix`, `ManifestCode.ExpiresUnix`, `ManifestDraft.CreatedUnix`) in services/cron/tasks_basic.go
- [X] T106 Ensure all app pages, assertions, installation tokens and user-to-server tokens are refused when `[apps] ENABLED=false` while data is kept, extending `TestAppInstallationToken` with a feature-off case in tests/integration/app_token_test.go
- [X] T107 [P] Playwright e2e test register → install → suspend UI flow using semantic locators in tests/e2e/apps.test.ts
- [X] T108 Run `make generate-swagger` and `make swagger-validate`, committing templates/swagger/v1_json.tmpl — *Note: the generated specs now live in templates/swagger/v1-swagger.generated.json and v1-openapi3.generated.json (tag added in v1-input.json); both regenerated and the spec validates*
- [X] T109 Run `make fmt`, `make lint-go`, `make lint-templates`, `make lint-js`, `make lint-css` and fix findings at the cause
- [X] T110 Run `make test-migration` and the quickstart.md automated checks; walk the quickstart.md manual scenario — *Note: `make test-migration`, all listed unit, integration and e2e (chromium, firefox, webkit) checks pass. Nobody is available to click through the manual scenario, so its steps are covered by the story integration tests and the e2e flow instead*
- [X] T111 Prepare the companion docs PR for the config cheat sheet (`[apps]` section) and user-facing docs for apps, per docs/development.md — *Decision: the docs live in the separate gitea/docs repository and this step must not push or open PRs; the `[apps]` section text in custom/conf/app.example.ini is written to be copied verbatim into the cheat sheet, and the user-facing docs PR is left to the maintainer opening the code PR*

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks all stories
- **US1 (Phase 3)**: depends on Foundational
- **US2 (Phase 4)**: depends on US1 (an app must exist to install)
- **US3 (Phase 5)**: depends on US1 (keys) and US2 (installations)
- **US4 (Phase 6)**: depends on US2; its test depends on US3 tokens
- **US5 (Phase 7)**: depends on US2; lifecycle events for suspend/uninstall hook into US4 services
- **US6 (Phase 8)**: depends on US2 and on `extDoerAppUser` from T053 (US3)
- **US7 (Phase 9)**: depends on US1 (`CreateApp`, key generation)
- **US8 (Phase 10)**: depends on US2; token assertions in its test depend on US3
- **US9 (Phase 11)**: depends on US3 (bot pushes with tokens)
- **Polish (Phase 12)**: depends on all desired stories

### Story completion order

```text
Setup → Foundational → US1 → US2 → US3 → US4   (P1, MVP)
                         │      ├──→ US5, US6, US8 (after US3)
                         └──→ US7               (only needs US1)
                                US3 ──→ US9
```

### Within Each User Story

- Write the integration test first and see it fail
- Models before services, services before handlers, handlers before templates and route registration
- Locale strings can be added in parallel with templates

### Parallel Opportunities

- T002, T003, T004 in Setup
- T006, T008–T017, T019, T020, T022, T023 in Foundational once T005 and T007 exist
- After US2: US5, US6 (after T053), US7 and US8 can proceed in parallel by different developers
- Tests marked [P] in each story are independent files

---

## Parallel Example: User Story 1

```bash
# After T025 (CreateApp) exists:
Task: "Key generation with two-key limit in services/app/key.go"                  # T028
Task: "Logo upload and identicon fallback in services/app/logo.go"                # T029
Task: "Templates for app list, form, permissions, general, keys in templates/shared/app/"  # T033
Task: "Event checkbox script in web_src/js/features/app-permissions.ts"           # T034
Task: "settings.apps.* locale strings in options/locale/locale_en-US.json"         # T035
```

## Parallel Example: User Story 3

```bash
Task: "TestAppAssertion in services/auth/app_assertion_test.go"                                   # T049
Task: "TestGetAppInstallationTokenRepoPermission in models/perm/access/repo_permission_app_test.go"  # T050
Task: "TestAppInstallationToken in tests/integration/app_token_test.go"                          # T051
```

---

## Implementation Strategy

### MVP First (P1 stories)

1. Phase 1 Setup and Phase 2 Foundational
2. US1 → validate `TestAppRegistration`
3. US2 → validate `TestAppInstallation`
4. US3 → validate `TestAppAssertion`, `TestGetAppInstallationTokenRepoPermission`, `TestAppInstallationToken`
5. US4 → validate `TestAppSuspend`
6. **STOP and VALIDATE** quickstart.md steps 1–4: this is the smallest shippable replacement for machine users (G1–G4); US1 alone is only a developer-facing increment

### Incremental Delivery

1. P1 (US1–US4) → MVP
2. US5 events → event-driven apps
3. US6 user-to-server → portals acting for users
4. US7 manifests, US8 permission evolution, US9 branch protection

### Parallel Team Strategy

After US2: developer A on US3/US4, B on US5, C on US7; US6 and US8 start once T053 lands.

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- Tasks touching `routers/web/web.go`, `routers/api/v1/api.go` and `options/locale/locale_en-US.json` from different stories must not run concurrently
- Commit after each task or logical group with Conventional Commits and an `Assisted-by` trailer (AGENTS.md)
- Avoid theoretical edge cases; the spec's edge cases are the ones to cover
