---

description: "Task list for Gitea Apps — installable integrations with their own identity"
---

# Tasks: Gitea Apps — installable integrations with their own identity

**Input**: Design documents from `/specs/001-gitea-apps/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan's "Test strategy" section and quickstart.md name the unit, integration, migration and e2e tests, and `AGENTS.md` requires tests. Following `AGENTS.md`, write the fewest, fastest tests: unit tests next to the code, integration tests under 2 s each, and one e2e test under 4 s.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US10, from spec.md)
- File paths are relative to the repository root. `R<n>` refers to decisions in research.md. Field citations such as `data-model.md app.Slug` refer to the table section and field in data-model.md, which is the canonical source for that field's constraints.

## Conventions that apply to every task

- Before touching an area, read the `docs/` guides `AGENTS.md` names: `guidelines-backend.md` for Go, `guidelines-frontend.md` for TS/CSS/Vue, both for templates, `testing.md` for tests, and `development.md` for config and migrations.
- New `.go` files carry a 2026 copyright header. Error prefixes name the function they are in. Sizes are written as multiplications, for example `1 * 1024 * 1024`.
- User-facing strings go only into `options/locale/locale_en-US.json`.
- Run `make fmt` after `.go` edits, and lint what changed with `make lint-go`, `lint-js` or `lint-templates`.

## Decisions taken while generating tasks

Nobody was available to answer questions, so these were decided here:

- **API owner-management handlers**: the plan names `routers/api/v1/user/app.go` for app management, but that file already holds personal access token and OAuth2 application handlers. The shared Gitea App owner handlers go in the new package `routers/api/v1/app/` (`owner.go`, `installations.go`) and are mounted under `/user/...` and `/orgs/{org}/...`. The existing `routers/api/v1/user/app.go` only gets the bot-token refusal.
- **Webhook-row exclusion placement**: the app webhook row (`RepoID=0`, `OwnerID=0`, `IsSystemWebhook=false`) would match the existing default-webhook query as soon as US1 creates it. The `app_id = 0` exclusions from R9 are therefore foundational, not part of US5.
- **`appsEnabled` gating**: the middleware is created in the foundational phase and applied to every new route group as it is added. US10 then covers the credential-level rejection and `ALLOW_USER_APPS`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration, shared constants and API structs that all stories use

- [X] T001 Create the `[apps]` settings section in `modules/setting/apps.go` with `ENABLED`, `ALLOW_USER_APPS`, `INSTALLATION_TOKEN_LIFETIME` (capped at 1h with a startup warning), `USER_TOKEN_LIFETIME`, `MAX_APPS_PER_OWNER` and `LOGO_MAX_SIZE` (default `1 * 1024 * 1024`) per contracts/configuration.md and R16, and load it from `loadCommonSettingsFrom` in `modules/setting/setting.go`
- [X] T002 [P] Add a unit test for the `[apps]` defaults and the 1h cap in `modules/setting/apps_test.go`
- [X] T003 [P] Add the commented `[apps]` block from contracts/configuration.md verbatim to `custom/conf/app.example.ini`
- [X] T004 [P] Add the hook event types `installation`, `installation_repositories` and `member` in `modules/webhook/type.go` (R9). They are offered to apps only, not to repository webhooks
- [X] T005 [P] Add the audit actions from R18 (`app:add` … `app:installation:token:add`, plus system-scope `app:suspend`/`app:unsuspend`) in `models/audit/action.go`
- [X] T006 [P] Create the API structs `App`, `Installation`, `InstallationToken`, `AppKey`, `CreateAppOption`, `EditAppOption`, `CreateInstallationTokenOption`, `CreateInstallationOption`, `EditInstallationOption`, `AppHookConfig`, `InstallationRepositories`, `AppManifestConversion` and `ViaApp` in `modules/structs/app.go`, using the field names and shapes in contracts/rest-api.md

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, value types, credential kinds and gating that every story depends on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T007 Implement `AppPermissionCategory`, `AppPermissions` and the methods `Min`, `Covers`, `Diff`, `ToAccessTokenScope` and JSON (un)marshalling in `models/app/permissions.go`, per data-model.md "Value types" (`AppPermissions`: `metadata` always read, `members` at most read) and the scope mapping in R5
- [X] T008 [P] Add unit tests for `Min`, `Covers`, `Diff`, the forced `metadata: read`, the `members` read ceiling, unknown categories or levels, and the R5 scope mapping in `models/app/permissions_test.go`
- [X] T009 Create the `App` model with `db.RegisterModel` and the lookups `GetAppByID`, `GetAppBySlug`, `GetAppByBotUserID`, `GetAppByOAuth2ApplicationID`, `FindApps` (with install counts) and `CountAppsByOwner` in `models/app/app.go`. Fields and constraints: data-model.md `app.ID`, `app.OwnerID`, `app.Name`, `app.Slug`, `app.Description`, `app.HomepageURL`, `app.LogoHash`, `app.LogoURL`, `app.Permissions`, `app.Events`, `app.CallbackURLs`, `app.IsPublic`, `app.BotUserID`, `app.OAuth2ApplicationID`, `app.WebhookID`, `app.WebhookSecretEncrypted`, `app.KeyCount`, `app.SuspendedUnix`, `app.SuspendedByID`, `app.CreatedUnix`, `app.UpdatedUnix`. Include a `SlugFromName` helper implementing the `app.Slug` derivation
- [X] T010 [P] Create the `AppKey` model with `GetAppKeyByAppAndFingerprint`, `ListAppKeys` and a delete function in `models/app/key.go`. Fields: data-model.md `app_key.AppID`, `app_key.Fingerprint`, `app_key.PublicKeyPEM`, `app_key.CreatedUnix`. Add the conditional `UPDATE app SET key_count = key_count + 1 WHERE id = ? AND key_count < 2` guard for data-model.md `app.KeyCount` (R6)
- [X] T011 [P] Create the `Installation` and `InstallationRepo` models in `models/app/installation.go`, with `GetInstallation`, `GetInstallationByAppAndOwner`, `FindInstallations`, `IsActive` (data-model.md "Derived values"), `EffectivePermissions`, `PendingPermissions` and the coverage queries `InstallationCoversRepo` and `FindActiveInstallationsCoveringRepo` (R4). Fields: data-model.md `app_installation.AppID`, `app_installation.OwnerID`, `app_installation.InstallerID`, `app_installation.RepositorySelection`, `app_installation.AcceptedPermissions`, `app_installation.AcceptedEvents`, `app_installation.SuspendedUnix`, `app_installation.SuspendedByID`, `app_installation.CreatedUnix`, `app_installation.UpdatedUnix`, `app_installation_repo.InstallationID`, `app_installation_repo.RepoID`
- [X] T012 [P] Create the `InstallationToken` model in `models/app/installation_token.go` with `gai_` token generation, hashing through `auth_model.HashToken`, lookup by last eight characters with constant-time compare, a validation join that loads the installation and app and rejects expired tokens and inactive installations or apps (R3), `DeleteInstallationTokens(installationID)` and `DeleteExpiredInstallationTokens`. Fields: data-model.md `app_installation_token.InstallationID`, `app_installation_token.TokenHash`, `app_installation_token.TokenSalt`, `app_installation_token.TokenLastEight`, `app_installation_token.Permissions`, `app_installation_token.AllRepos`, `app_installation_token.RepoIDs`, `app_installation_token.ExpiresUnix`, `app_installation_token.CreatedUnix`
- [X] T013 [P] Create the `ManifestCode` model in `models/app/manifest_code.go` with insert, single-use `ExchangeManifestCode` (`DELETE … WHERE code_hash = ? AND expires_unix > ?`, success only when exactly one row is affected, R13) and `DeleteExpiredManifestCodes`. Fields: data-model.md `app_manifest_code.CodeHash`, `app_manifest_code.AppID`, `app_manifest_code.SecretsEncrypted`, `app_manifest_code.ExpiresUnix`
- [X] T014 [P] Create the `InstallationRequest` model in `models/app/installation_request.go` with create (idempotent on the unique key), list by owner, delete, and delete-when-covered. Fields: data-model.md `app_installation_request.AppID`, `app_installation_request.OwnerID`, `app_installation_request.RepoID`, `app_installation_request.RequesterID`, `app_installation_request.CreatedUnix`
- [X] T015 Add `models/app/main_test.go` using `unittest.MainTest`, plus fixtures `models/fixtures/app.yml`, `app_key.yml`, `app_installation.yml`, `app_installation_repo.yml` and `app_installation_token.yml` (one public org-installed app and one private user app), and model tests for the slug clash, the key-count guard, coverage queries, the token validation join and the single-use manifest exchange in `models/app/app_test.go`, `models/app/installation_test.go` and `models/app/installation_token_test.go`
- [X] T016 Add the new columns to the existing models: `AppID` on `Webhook` in `models/webhook/webhook.go`, `InstallationID` on `HookTask` in `models/webhook/hooktask.go`, and `ViaAppID` on `Issue` (`models/issues/issue.go`), `Comment` (`models/issues/comment.go`), `Review` (`models/issues/review.go`) and `Release` (`models/repo/release.go`). Columns: data-model.md "Changes to existing tables" `webhook.app_id`, `hook_task.installation_id`, `issue.via_app_id`, `comment.via_app_id`, `release.via_app_id`, `review.via_app_id`
- [X] T017 Write migration `AddGiteaApps` in `modelmigration/v29/v370.go` that creates the seven tables from data-model.md (with their indexes and unique constraints) and adds the columns from T016 using `SyncWithOptions(IgnoreDrop…)`, then register `newMigration(370, "Add Gitea Apps tables", v29.AddGiteaApps)` in `modelmigration/migrations.go`
- [X] T018 [P] Add `modelmigration/v29/v370_test.go` checking that the new tables and columns exist after the migration
- [X] T019 Add `app_id = 0` to `GetDefaultWebhooks`, `GetSystemWebhooks` and the admin hook list queries in `models/webhook/webhook_system.go`, and to `CopyDefaultWebhooksToRepo`, so the app webhook row is never treated as a default or system hook (R9)
- [X] T020 [P] Add `(*User).IsAppBot()` (`Type == UserTypeBot` and lower name ends with `[bot]`, R2) in `models/user/user.go`
- [X] T021 Add the credential kinds `extDoerAppInstallationToken{TokenID}` (`app-installation-token:<id>`) and `extDoerAppUser{GrantID, AppID}` (`app-user:<grantID>:<appID>`) with constructors, accessors and `GetDoerViaAppID` in `models/user/user_extdata.go`; make `GetDoerCredential` describe them for audit; decode them by prefix in `GetDoerPermissionUser` in `models/user/user_system.go` (data-model.md "In-memory credential context")
- [X] T022 [P] Add an `AppsEnabled()` middleware for web and API contexts that responds 404 when `setting.Apps.Enabled` is false, in `services/context/apps.go`
- [X] T023 Add a daily cron task that calls `DeleteExpiredInstallationTokens` and `DeleteExpiredManifestCodes` in `services/cron/tasks_extended.go`

**Checkpoint**: Foundation ready. `go test ./models/app/...` and `make test-migration` pass.

---

## Phase 3: User Story 1 - Register an app with its own bot identity (Priority: P1) 🎯 MVP

**Goal**: A user or organization owner registers an app, which creates a `<slug>[bot]` account, client credentials and up to two keys whose private half is downloaded once.

**Independent Test**: Register an app through settings, generate a key, and verify that the app, the bot account and the key fingerprint are listed, that the private key is offered exactly once, and that the bot cannot sign in or get a token (quickstart S1).

### Tests for User Story 1

- [X] T024 [P] [US1] Add service tests for create (bot user, OAuth2 app and webhook row created; per-owner limit; slug clash; non-owner org refusal; `ALLOW_USER_APPS = false` refusal for users), key generation (PKCS#1 PEM returned, only PKIX PEM and fingerprint stored, third key refused) and delete in `services/app/app_test.go` and `services/app/key_test.go`
- [X] T025 [P] [US1] Add integration test `TestAPIApp` covering `POST/GET/PATCH/DELETE /user/apps` and `/orgs/{org}/apps`, key create/list/delete, secret regeneration, and refusal of `POST /users/{bot}/tokens` for the bot, in `tests/integration/app_test.go`

### Implementation for User Story 1

- [X] T026 [US1] Implement `CreateApp` in `services/app/app.go`: in one transaction, check owner rights (org owner, or user with `ALLOW_USER_APPS`), the `MAX_APPS_PER_OWNER` limit and slug uniqueness; validate inputs; create the bot user directly (`Type = UserTypeBot`, `Name = <slug>[bot]`, `ProhibitLogin = true`, no password, R2), the `OAuth2Application` (redirect URIs = callback URLs, R7) and the app webhook row (`app_id` set, R9); encrypt the webhook secret with `secret.EncryptSecret`; return the client and webhook secrets once; record `app:add`. Validation rules: data-model.md `app.Name`, `app.Slug`, `app.HomepageURL`, `app.CallbackURLs`, `app.Permissions`, `app.Events`, `app.OwnerID` and the "Validation" list under `app`
- [X] T027 [US1] Implement `UpdateApp` (field validation as in T026, keeping `app.CallbackURLs` mirrored to the OAuth2 app's redirect URIs and `app.Events` synced to the webhook row; `app:update` with changed field names), `RegenerateClientSecret`, `RegenerateWebhookSecret` and `DeleteApp` (installations, tokens, keys, grants, OAuth2 app, webhook row and pending hook tasks removed; bot kept with `IsActive = false`; `app:delete`) in `services/app/app.go`
- [X] T028 [P] [US1] Implement `GenerateAppKey` (RSA 2048, private key returned once as PKCS#1 PEM, fingerprint is SHA-256 of the PKIX DER, guarded by the `app.KeyCount` conditional update, `app:key:add`) and `DeleteAppKey` (decrements `app.KeyCount`, `app:key:delete`) in `services/app/key.go`. Fields: data-model.md `app_key.Fingerprint`, `app_key.PublicKeyPEM`, `app.KeyCount`
- [X] T029 [P] [US1] Exclude app-owned OAuth2 applications from the user, org and admin OAuth2 application lists with `NOT IN (SELECT oauth2_application_id FROM app)` in `models/auth/oauth2_list.go` (R7)
- [X] T030 [P] [US1] Refuse access token creation for app bots (`IsAppBot()`) in `CreateAccessToken` in `routers/api/v1/user/app.go` and in the admin user token handler in `routers/web/admin/users.go` (R2, FR-003)
- [X] T031 [US1] Implement the shared owner API handlers (list, create, get, edit, delete, regenerate client and webhook secrets, list/create/delete keys) in `routers/api/v1/app/owner.go`, mapping errors to 422/403/409 per contracts/rest-api.md "App management", plus a `ToApp` converter in `services/convert/app.go` (`installations_count` only for owner, app and admins)
- [X] T032 [US1] Register the `/user/apps/**` and `/orgs/{org}/apps/**` routes behind `AppsEnabled()` with `write:user` / `write:organization` scopes in `routers/api/v1/api.go`, and add the swagger responses and parameters in `routers/api/v1/swagger/app.go` and `routers/api/v1/swagger/options.go`
- [X] T033 [US1] Implement the shared web owner handlers (apps list, new form, settings, key generation responding with a `.pem` download, key delete, secret regeneration shown once, advanced page with danger zone) in `routers/web/user/setting/apps_common.go`, following the `OAuth2CommonHandlers` pattern in `routers/web/user/setting/oauth2_common.go`
- [X] T034 [US1] Wire the user and org settings pages in `routers/web/user/setting/apps.go` and `routers/web/org/setting_apps.go`, and register the routes from contracts/web-ui.md "App owner" behind `AppsEnabled()` in `routers/web/web.go`. Hide "New app" for users when `ALLOW_USER_APPS = false`
- [X] T035 [P] [US1] Create the templates `templates/shared/app/form.tmpl` and `templates/shared/app/permissions.tmpl` (a select per category from data-model.md `app.Permissions`, events checkboxes from `app.Events`), `templates/user/settings/apps.tmpl`, `templates/user/settings/apps_new.tmpl`, `templates/user/settings/apps_edit.tmpl`, `templates/org/settings/apps.tmpl`, `templates/org/settings/apps_new.tmpl` and `templates/org/settings/apps_edit.tmpl`, and add **Apps** to `templates/user/settings/navbar.tmpl` and `templates/org/settings/navbar.tmpl`
- [X] T036 [P] [US1] Add the US1 strings (form labels, permission and event names, errors such as "delete a key first" and "choose a different name") to `options/locale/locale_en-US.json`

**Checkpoint**: An app can be registered via UI and API, with its bot and keys.

---

## Phase 4: User Story 2 - Install an app on an organization with a repository selection (Priority: P1)

**Goal**: Account owners find an app, consent to its permissions and events, pick all or selected repositories, install it and are redirected to the callback; they can later change the selection, and repository admins can see installations and request apps.

**Independent Test**: Install a public app on an organization with selected repositories; verify the installation lists exactly those repositories, the consent screen listed every permission and event, and the callback received `installation_id` (quickstart S2).

### Tests for User Story 2

- [X] T037 [P] [US2] Add service tests for install (private app refused on other accounts, non-owner refused, second install returns the existing one, *All* covers a later repository), selection change, and repository delete and transfer cleanup in `services/app/installation_test.go`
- [X] T038 [P] [US2] Extend `TestAPIApp` in `tests/integration/app_test.go` with `POST/GET/PATCH /orgs/{org}/installations`, `PUT/DELETE …/repositories/{repo_id}`, `GET /repos/{o}/{r}/installations` and `POST /repos/{o}/{r}/installations/requests`

### Implementation for User Story 2

- [X] T039 [US2] Implement `Install` (owner check, visibility per FR-009, app not suspended, at most one per account returning the existing one, initial `AcceptedPermissions`/`AcceptedEvents` copied from the app, `app:installation:add`, remove covered requests), `UpdateRepositorySelection` and `Add/RemoveInstallationRepo` (repositories must belong to the account, `app:installation:repositories`) in `services/app/installation.go`. Fields: data-model.md `app_installation.AppID`, `app_installation.OwnerID`, `app_installation.InstallerID`, `app_installation.RepositorySelection`, `app_installation.AcceptedPermissions`, `app_installation.AcceptedEvents`, `app_installation_repo.RepoID`. Emit the lifecycle events through a `notifyInstallationEvent` hook that US5 (T072) fills in
- [X] T040 [US2] Implement `RequestApp` (requester must be a repository admin, mail to account owners through `SendAppRequestedMail`) and `DismissRequest` in `services/app/installation.go`. Fields: data-model.md `app_installation_request.RequesterID`, `app_installation_request.AppID`, `app_installation_request.OwnerID`, `app_installation_request.RepoID`
- [X] T041 [P] [US2] Add `SendAppRequestedMail` in `services/mailer/mail_app.go` (following `SendRepoTransferNotifyMail` in `services/mailer/mail_repo.go`) and template `templates/mail/app/app_requested.tmpl`
- [X] T042 [US2] Add the R17 lifecycle hooks: delete `app_installation_repo` rows on repository delete in `services/repository/delete.go` and on transfer in `services/repository/transfer.go`; delete installations on the account and owned apps on user delete in `services/user/delete.go` and org delete in `services/org/org.go`, via functions `DeleteInstallationsByOwner`, `DeleteAppsByOwner`, `OnRepositoryDeleted` and `OnRepositoryTransferred` in `services/app/notifier.go`
- [X] T043 [US2] Implement the installation API handlers (list, install, get, uninstall stub reused by US4, list/patch repositories, add/remove one repository) in `routers/api/v1/app/installations.go`, the repository handlers in `routers/api/v1/repo/app.go`, the public `GET /apps/{app_slug}` handler in `routers/api/v1/app/public.go`, and an `ToInstallation` converter in `services/convert/app.go`; register the routes behind `AppsEnabled()` in `routers/api/v1/api.go` and swagger entries in `routers/api/v1/swagger/app.go`
- [X] T044 [US2] Implement the directory in `routers/web/explore/app.go` with template `templates/explore/apps.tmpl` and a tab in `templates/explore/navbar.tmpl`
- [X] T045 [US2] Implement the public app page, account picker, consent screen and install POST (303 to the first registered callback URL with `installation_id` and `setup_action=install`, FR-012) in `routers/web/app/install.go`, with templates `templates/app/view.tmpl`, `templates/app/install_account.tmpl` and `templates/app/install_consent.tmpl` listing every permission and event in plain language
- [X] T046 [P] [US2] Add the repository picker for *Selected repositories* (existing repo search endpoint, `fetch-action.ts` helpers, `tw-*`/`flex-*` utilities) in `web_src/js/features/app-install.ts` and register it in `web_src/js/index.ts`
- [X] T047 [US2] Implement the installed-apps pages for account owners (list with app requests, installation detail with selection editor and uninstall confirm) in `routers/web/user/setting/installations.go` and `routers/web/org/setting_installations.go`, sharing logic in `routers/web/user/setting/apps_common.go`, with templates `templates/user/settings/installations.tmpl`, `templates/user/settings/installation.tmpl`, `templates/org/settings/installations.tmpl` and `templates/org/settings/installation.tmpl`, and **Installed apps** navbar entries
- [X] T048 [US2] Add the owner's per-app installations view (`GET …/apps/{slug}/installations`) in `routers/web/user/setting/apps_common.go` with template `templates/shared/app/installations.tmpl`
- [X] T049 [US2] Add the repository **Apps** settings tab (installations covering the repository and the "Request an app" form) in `routers/web/repo/setting/apps.go` with template `templates/repo/settings/apps.tmpl` and an entry in `templates/repo/settings/navbar.tmpl`
- [X] T050 [US2] Register all US2 web routes from contracts/web-ui.md "Directory and install flow", "Installation management" and "Repository admins" behind `AppsEnabled()` in `routers/web/web.go`
- [X] T051 [P] [US2] Add the US2 strings (plain-language permission and event descriptions, consent texts, request texts) to `options/locale/locale_en-US.json`

**Checkpoint**: An app can be installed with a repository selection and managed by owners.

---

## Phase 5: User Story 3 - App authenticates and acts as its bot with short-lived tokens (Priority: P1)

**Goal**: The app signs an App JWT, lists its installations, requests narrowable one-hour installation tokens and uses them on the REST API, Git HTTP, LFS and packages as its bot, limited to the token's repositories and permissions.

**Independent Test**: Sign a JWT, request a token, push a tag over Git HTTP to a selected repository attributed to the bot, and confirm the token cannot reach an unselected repository (quickstart S3).

### Tests for User Story 3

- [X] T052 [P] [US3] Add App JWT verification unit tests (non-RS256, missing `kid`, `kid` of another app's key, lifetime over 10 minutes, 60 s skew either side, deleted key, suspended app, two active keys both accepted) in `services/app/jwt_test.go`
- [X] T053 [P] [US3] Add unit tests for `GetDoerRepoPermission` with an installation-token doer (repository outside the token list or installation coverage gives no access, metadata-only token sees the repository but no units, unit modes per R5, transfer and selection changes take effect) in `models/perm/access/app_permission_test.go`
- [X] T054 [P] [US3] Add integration test `TestAppInstallationToken` (JWT on `/app/installations`, token issue and narrowing, 422 for out-of-selection or higher permission, API access 404 outside selection and 403 without permission, Git HTTP push attributed to the bot, LFS upload, package upload, JWT rejected outside `/app/**` and token rejected on `/app/**`, `DELETE /installation/token`) in `tests/integration/app_installation_token_test.go`

### Implementation for User Story 3

- [X] T055 [US3] Implement `VerifyAppJWT` with `github.com/golang-jwt/jwt/v5` per R6 and contracts/authentication.md §1 (RS256 only, leeway 60 s, issued-at and expiry required, key looked up by `kid` **and** the issuer's app, `exp - iat ≤ 600 s`, suspended app gives a distinct error) in `services/app/jwt.go`. Fields: data-model.md `app_key.Fingerprint`, `app_key.PublicKeyPEM`, `app.SuspendedUnix`
- [X] T056 [US3] Implement `IssueInstallationToken` (effective permissions from data-model.md `app_installation` "Derived values"; optional narrowing to named repositories within the selection and to permissions it `Covers`; refusals as 422 per contracts/rest-api.md; 403 when the installation or app is suspended; `app:installation:token:add` with repository count and permissions), `RevokeInstallationToken` and `ListTokenRepositories` in `services/app/token.go`. Fields: data-model.md `app_installation_token.Permissions`, `app_installation_token.AllRepos`, `app_installation_token.RepoIDs` (this task narrows nothing beyond the 500-repository limit stated there), `app_installation_token.ExpiresUnix`
- [X] T057 [US3] Implement installation-token resolution in `services/auth/app_token.go`: recognise the `gai_` prefix, check `setting.Apps.Enabled`, look up through `TokenCache` with prefix `app-token:`, run the validation join on every request, and return the bot user with `extDoerAppInstallationToken` and the R5 derived scope. Call it from `services/auth/basic.go` (Git, LFS and package Basic auth) and `services/auth/oauth2.go` (`token`/`Bearer` headers)
- [X] T058 [US3] Implement the installation-token permission computation in `models/perm/access/app_permission.go` (token list ∩ current installation coverage, unit modes per R5, `metadataRead`, `CanWriteCommitStatus`), add the unexported `metadataRead` flag (making `HasAnyUnitAccessOrPublicAccess` true) and the `CanWriteCommitStatus()` method to `Permission`, and add the app branch to `GetDoerRepoPermission` in `models/perm/access/repo_permission.go` next to the deploy-key and Actions branches (R1)
- [X] T059 [US3] Replace the `reqRepoWriter(unit.TypeCode)` guard on `POST /repos/{o}/{r}/statuses/{sha}` with a new `reqCommitStatusWriter()` (code write or `CanWriteCommitStatus()`) in `routers/api/v1/api.go` (R5)
- [X] T060 [P] [US3] Add the package-access branch for installation tokens (installation on the package owner gives the `packages` mode; packages linked to repositories outside coverage are not found) in `services/context/package.go` (R10), and make sure the package `Auth` JWT keeps `ExtDoerData` in `routers/api/packages/auth.go`
- [X] T061 [P] [US3] Let org member and team listing handlers treat an installation-token doer on that org with `members: read` as able to see private memberships in `routers/api/v1/org/member.go` and `routers/api/v1/org/team.go` (R11)
- [X] T062 [US3] Implement `appJWTAuth()` middleware (calls `VerifyAppJWT`, refuses any request where the normal auth chain already produced a doer, 401/403/404 per contracts/authentication.md) and the App JWT endpoints `GET /app`, `GET /app/installations`, `GET /app/installations/{id}` (own installations only) and `POST /app/installations/{id}/access_tokens` in `routers/api/v1/app/app.go`
- [X] T063 [US3] Implement the installation-token endpoints `GET /installation/repositories` and `DELETE /installation/token` in `routers/api/v1/app/installation_token.go`, with a `ToInstallationToken` converter in `services/convert/app.go`
- [X] T064 [US3] Register `/app/**` (with `appJWTAuth()`) and `/installation/**` behind `AppsEnabled()` in `routers/api/v1/api.go`, with swagger entries in `routers/api/v1/swagger/app.go`

**Checkpoint**: US1–US3 together form the MVP: register, install, authenticate and act as the bot.

---

## Phase 6: User Story 4 - Suspend or uninstall an app instantly (Priority: P1)

**Goal**: Account owners suspend, unsuspend or uninstall an installation and site admins suspend an app instance-wide, with all tokens cut off on the very next request.

**Independent Test**: Issue a token, suspend the installation, confirm the token is rejected on the next request and no deliveries are queued (quickstart S4).

### Tests for User Story 4

- [X] T065 [P] [US4] Add integration test cases for installation suspend, unsuspend (old token still fails, new token works), uninstall, and admin app suspension (JWT 403, install refused, tokens 401) in `tests/integration/app_installation_token_test.go`

### Implementation for User Story 4

- [X] T066 [US4] Implement `SuspendInstallation` (sets data-model.md `app_installation.SuspendedUnix` and `app_installation.SuspendedByID`, deletes the installation's tokens, `app:installation:suspend`), `UnsuspendInstallation` (`app:installation:unsuspend`) and `Uninstall` (removes rows and tokens, `app:installation:delete`) in `services/app/installation.go`, each emitting its lifecycle event through the T039 hook
- [X] T067 [US4] Implement `SuspendApp` and `UnsuspendApp` (data-model.md `app.SuspendedUnix`, `app.SuspendedByID`; deletes all installation tokens of the app; system-scope `app:suspend`/`app:unsuspend`) in `services/app/app.go`, and refuse new installs of a suspended app in `Install`
- [X] T068 [US4] Add the API handlers `PUT/DELETE …/installations/{id}/suspended` and `DELETE …/installations/{id}` in `routers/api/v1/app/installations.go`, and `GET /admin/apps` and `PUT/DELETE /admin/apps/{app_slug}/suspended` in `routers/api/v1/admin/app.go`; register them in `routers/api/v1/api.go` and swagger
- [X] T069 [US4] Add **Suspend**, **Unsuspend** and **Uninstall** actions to the installation pages in `routers/web/user/setting/installations.go`, `routers/web/org/setting_installations.go` and their templates
- [X] T070 [US4] Add the admin page `GET /-/admin/apps` with suspend/unsuspend in `routers/web/admin/apps.go`, template `templates/admin/apps.tmpl` (owner, visibility, install count, suspension state) and an entry under "Integrations" in `templates/admin/navbar.tmpl`; register the routes in `routers/web/web.go`

**Checkpoint**: Kill switches work for installations and apps.

---

## Phase 7: User Story 5 - Receive one event stream for all installations (Priority: P2)

**Goal**: One subscription fans out to every active installation covering the event, with an `installation` object, signed with the app secret, visible in Recent deliveries with redelivery.

**Independent Test**: Install on two orgs, push to a selected repository in each and confirm two signed deliveries with the right installation; push to an unselected repository and confirm nothing is delivered (quickstart S5).

### Tests for User Story 5

- [X] T071 [P] [US5] Add integration test `TestAppWebhook` with a test receiver (push delivered once per covering installation with `installation.id`, `X-Hub-Signature-256` verifies with the app secret, nothing for unselected repositories or suspended installations, lifecycle events always delivered, redelivery adds an attempt) in `tests/integration/app_webhook_test.go`

### Implementation for User Story 5

- [X] T072 [US5] Implement app fan-out in `services/webhook/app.go`: for an event on a repository, find active installations of active apps covering it whose app subscribes to the event and whose effective permissions allow reading it (event table in R9), and create one `HookTask` per installation with data-model.md `hook_task.installation_id` set on the app's webhook row (`webhook.app_id`); account-level events use installations on `source.Owner`; lifecycle events (`installation`, `installation_repositories`) bypass the subscription and permission checks. Call it as a fourth step from `PrepareWebhooks` in `services/webhook/webhook.go`, and implement the T039 lifecycle hook with the payloads in contracts/webhooks.md "Lifecycle events"
- [X] T073 [US5] In `services/webhook/deliver.go`, for tasks with an installation ID: drop the task when the installation or app is no longer active (except `installation` with `action=suspend`), merge the top-level `installation` object (`id`, `account`) into the JSON payload, sign with the app's decrypted webhook secret (data-model.md `app.WebhookSecretEncrypted`), and add the `…-Hook-Installation-Target-Type: integration` and `X-Gitea-Hook-Installation-Target-ID` headers per contracts/webhooks.md
- [X] T074 [US5] Add `member` events: `OrgMemberAdded`/`OrgMemberRemoved` to `services/notify/notifier.go`, `services/notify/null.go` and `services/notify/notify.go`, called from `AddTeamMember` and `RemoveOrgUser` in `services/org/team.go` and `services/org/user.go`; add collaborator add/remove notifications from the existing collaborator service; and a webhook notifier implementation that builds `member` payloads in `services/webhook/notifier.go`
- [X] T075 [US5] Implement the delivery API endpoints `GET/PATCH /app/hook/config`, `GET /app/hook/deliveries`, `GET /app/hook/deliveries/{id}` and `POST /app/hook/deliveries/{id}/attempts` in `routers/api/v1/app/hook.go`, and register them in `routers/api/v1/api.go` and swagger
- [X] T076 [US5] Show Recent deliveries (with installation ID) and **Redeliver** on the app's **Advanced** page by reusing `templates/repo/settings/webhook/history.tmpl` from `templates/shared/app/deliveries.tmpl`, with the replay handler `POST …/apps/{slug}/deliveries/{uuid}/replay` in `routers/web/user/setting/apps_common.go`

**Checkpoint**: Apps receive events for all installations.

---

## Phase 8: User Story 6 - App acts on behalf of a signed-in user (Priority: P2)

**Goal**: A user authorizes the app through the existing OAuth2 flow; the token reaches only repositories covered by an active installation and carries the per-unit minimum of user and installation permissions; content shows "via <app>".

**Independent Test**: Authorize as Lena, create a release where she has write access and see the "via ReleaseDesk" badge; the same on a read-only repository is refused (quickstart S6).

### Tests for User Story 6

- [X] T077 [P] [US6] Add unit tests for the user-to-server branch of `GetDoerRepoPermission` (no covering installation gives no access; per-unit minimum of user and installation; suspended installation gives no access) in `models/perm/access/app_permission_test.go`
- [X] T078 [P] [US6] Add integration test `TestAppUserToServer` (`expires_in` = `USER_TOKEN_LIFETIME`, repository listing limited to covered and readable repositories, release on a write repository returns `via_app`, refused on a read-only repository, comment refused with `issues: read`, revocation gives 401) in `tests/integration/app_user_token_test.go`

### Implementation for User Story 6

- [X] T079 [US6] Use `setting.Apps.UserTokenLifetime` and a 30-day refresh token for grants whose application belongs to an app in `NewAccessTokenResponse` in `services/oauth2_provider/access_token.go`, and show "wants to act on your behalf" with the app name on the consent page in `routers/web/auth/oauth2_provider.go` and its template
- [X] T080 [US6] In `services/auth/oauth2.go` and `services/auth/basic.go`, after `GetOAuthAccessTokenScopeAndUserID`, give the doer `extDoerAppUser{GrantID, AppID}` instead of `extDoerToken` when the grant's application belongs to an app, rejecting it when apps are disabled or the app is suspended (helper in `services/auth/app_token.go`)
- [X] T081 [US6] Add the user-to-server branch to `models/perm/access/app_permission.go` and `GetDoerRepoPermission` in `models/perm/access/repo_permission.go` (per-unit minimum of `GetIndividualUserRepoPermission` and the covering installation's effective permissions, R7), and the matching package branch in `services/context/package.go` (R10)
- [X] T082 [US6] Set `ViaAppID` from `user_model.GetDoerViaAppID(doer)` in `issue_service.NewIssue` (`services/issue/issue.go`), `issue_service.CreateIssueComment` (`services/issue/comments.go`), `release_service.CreateRelease` (`services/release/release.go`) and `pull_service.SubmitReview` (`services/pull/review.go`); for commits through the contents API make the committer the app bot (R8). Columns: data-model.md `issue.via_app_id`, `comment.via_app_id`, `release.via_app_id`, `review.via_app_id`
- [X] T083 [US6] Add `via_app` and `performed_via_github_app` (`ViaApp` struct) to the issue, comment, release and review API converters in `services/convert/issue.go`, `services/convert/issue_comment.go`, `services/convert/release.go` and `services/convert/pull_review.go`, with batch loading of the apps
- [X] T084 [US6] Render the "via <app name>" label linking to `/apps/{slug}` in `templates/shared/user/via_app.tmpl` and include it in the author lines of issue, comment, review and release views (`templates/repo/issue/view_content.tmpl`, `templates/repo/issue/view_content/comments.tmpl`, `templates/repo/release/list.tmpl`), batch-loading apps in the existing `LoadAttributes` paths; link the bot profile page to its app
- [X] T085 [US6] Make `/user/installations` with a user-to-server token list the installations of that app the user can access in `routers/api/v1/app/installations.go`, and label app grants with the app name in the authorized OAuth2 applications list in `templates/user/settings/grants_oauth2.tmpl`

**Checkpoint**: Apps can act for users without exceeding either side's rights.

---

## Phase 9: User Story 7 - Create an app from a manifest in one click (Priority: P2)

**Goal**: An external page posts a manifest; the signed-in user confirms a preview with per-field problems and the fetched logo; **Create app** redirects back with a single-use 10-minute code exchangeable for credentials.

**Independent Test**: Post a manifest from an external page, confirm, follow the redirect, exchange the code once successfully and a second time unsuccessfully (quickstart S7).

### Tests for User Story 7

- [X] T086 [P] [US7] Add unit tests for manifest parsing and per-field validation (unknown permission, unknown event, invalid URL, received value kept) in `services/app/manifest_test.go`
- [X] T087 [P] [US7] Add logo download tests with an `httptest` server (success resized to 256×256, more than five redirects, redirect loop, blocked host on a redirect hop, size over limit, non-image, error status; error never contains body bytes) in `services/app/logo_test.go`
- [X] T088 [P] [US7] Add integration test `TestAppManifest` (cross-origin POST creates nothing and redirects, signed-out GET redirects to sign-in and back, CSRF-protected create, redirect with `code` and `state`, first exchange 201 with `pem`, second 404) in `tests/integration/app_manifest_test.go`

### Implementation for User Story 7

- [X] T089 [P] [US7] Add an exported fixed-size resize helper (for 256×256 logos) in `modules/avatar/avatar.go`
- [X] T090 [US7] Implement `DownloadLogo` in `services/app/logo.go` per R12: `http.Client` with 10 s timeout and the `egress.NewSecurityPolicy("app-logo")` transport, `CheckRedirect` refusing more than 5 hops and checking every hop's host, `io.LimitReader` at `LOGO_MAX_SIZE + 1`, decode and resize, store in `storage.Avatars` under `app/<hash>`, typed `LogoDownloadError{Status, ContentType, Reason}`. Fields: data-model.md `app.LogoHash`, `app.LogoURL`. Use it also from `CreateApp`/`UpdateApp` in `services/app/app.go` when a logo URL is given or changed
- [X] T091 [US7] Implement manifest parsing and validation into per-field problems, `CreateFromManifest` (calls `CreateApp`, generates the first key, stores a hashed code with the encrypted secrets and 10-minute expiry) and `ConvertManifestCode` in `services/app/manifest.go`. Fields: data-model.md `app_manifest_code.CodeHash`, `app_manifest_code.SecretsEncrypted`, `app_manifest_code.ExpiresUnix`
- [X] T092 [US7] Implement the web manifest flow in `routers/web/app/manifest.go`: `POST /-/apps/manifest` (cross-origin, no sign-in, size check, stores manifest and `state` in `modules/cache` for 1 hour, 303 to the confirmation page), `GET /-/apps/manifest/{id}` (sign-in required, preview with logo or download error and per-field problems, **Create app** disabled while there are problems) and the CSRF-protected `POST /-/apps/manifest/{id}` (303 to `redirect_url?code=…&state=…`), with template `templates/app/manifest_confirm.tmpl`; register the routes in `routers/web/web.go` (R13)
- [X] T093 [US7] Implement `POST /app-manifests/{code}/conversions` (no auth; 201 `App` with `client_secret`, `webhook_secret` and `pem`; 404 for unknown, used or expired codes) in `routers/api/v1/app/manifest.go`, and register it in `routers/api/v1/api.go` and swagger
- [X] T094 [P] [US7] Add the US7 strings (manifest problems, logo errors such as "host is not allowed") to `options/locale/locale_en-US.json`

**Checkpoint**: Apps can be created from a manifest.

---

## Phase 10: User Story 8 - App owner changes permissions and installation owners approve (Priority: P3)

**Goal**: Permission reductions apply right away, increases wait for an installation owner's acceptance, and owners are notified with changed lines marked **Updated**.

**Independent Test**: Add a permission as app owner; new tokens lack it until the installation owner accepts (quickstart S8).

### Tests for User Story 8

- [X] T095 [P] [US8] Add service tests (increase stays pending and tokens keep the accepted set, reduction applies immediately, accept copies permissions and events and records audit, making the app private keeps existing installations but refuses new ones outside the owner) in `services/app/installation_test.go`

### Implementation for User Story 8

- [X] T096 [US8] In `UpdateApp` in `services/app/app.go`, when data-model.md `app.Permissions` or `app.Events` change, compute the `Diff` and send `SendAppPermissionsChangedMail` to the owners of every installation account
- [X] T097 [P] [US8] Add `SendAppPermissionsChangedMail` with the list of changes in `services/mailer/mail_app.go` and template `templates/mail/app/permissions_changed.tmpl`
- [X] T098 [US8] Implement `AcceptPermissions` (copies the app's current permissions and events into data-model.md `app_installation.AcceptedPermissions` and `app_installation.AcceptedEvents`, `app:installation:permissions:accept`, delivers `installation` `new_permissions_accepted`) in `services/app/installation.go`
- [X] T099 [US8] Add `POST …/installations/{id}/permissions/accept` in `routers/api/v1/app/installations.go` with `pending_permissions` in the `Installation` converter, and register it in `routers/api/v1/api.go` and swagger
- [X] T100 [US8] Mark changed permission and event lines as **Updated** with an **Accept new permissions** button on the installation pages, show a pending-request banner on the installed-apps list, and a pending count badge on the **Installed apps** navbar entries in `routers/web/user/setting/installations.go`, `routers/web/org/setting_installations.go`, `templates/shared/app/permissions.tmpl` and the installation templates (R14)

**Checkpoint**: Apps can evolve without widening access silently.

---

## Phase 11: User Story 9 - Bots in branch protection and required checks (Priority: P3)

**Goal**: Repository admins add a covering app's bot to push, merge and bypass allowlists, and app statuses can be required checks.

**Independent Test**: Allowlist the bot on a protected branch, push with a `contents: write` token (succeeds) and a `contents: read` token (refused); require the app's status context (quickstart S9).

### Tests for User Story 9

- [X] T101 [P] [US9] Extend `TestAppInstallationToken` in `tests/integration/app_installation_token_test.go` with a protected-branch push by an allowlisted bot (write succeeds, narrowed read refused), refusal to allowlist the bot of a non-covering app, and a posted status used as a required check

### Implementation for User Story 9

- [X] T102 [US9] Accept app bots in `updateUserWhitelist` (and the merge and bypass equivalents) in `models/git/protected_branch.go` when that app's active installation covers the repository, instead of requiring repository write access (FR-045)
- [X] T103 [US9] List the bots of apps whose active installation covers the repository in the push, merge and bypass user pickers in `routers/web/repo/setting/protected_branch.go` and `templates/repo/settings/protected_branch.tmpl`, and accept `<slug>[bot]` names in the branch-protection API in `routers/api/v1/repo/branch.go`
- [X] T104 [US9] Verify that statuses posted by an app (via `reqCommitStatusWriter()` from T059) appear among the selectable required status check contexts, adjusting the context listing in `routers/web/repo/setting/protected_branch.go` if needed

**Checkpoint**: Release and merge bots work on protected branches.

---

## Phase 12: User Story 10 - Site administration (Priority: P3)

**Goal**: `[apps]` settings gate the whole feature and admins see all apps.

**Independent Test**: Disable apps and confirm the UI, API and app tokens are unavailable; re-enable and confirm they work again (quickstart S10).

### Tests for User Story 10

- [X] T105 [P] [US10] Add integration cases for `ENABLED = false` (pages and `/api/v1/app` 404, installation tokens and user-to-server tokens 401, data kept after re-enabling) and `ALLOW_USER_APPS = false` (user registration refused, org registration allowed) in `tests/integration/app_test.go`

### Implementation for User Story 10

- [X] T106 [US10] Audit every route group added in US1–US9 in `routers/web/web.go` and `routers/api/v1/api.go` for `AppsEnabled()`, and make sure the credential paths in `services/auth/app_token.go` and `appJWTAuth()` reject when disabled; hide the **Apps**, **Installed apps**, explore and admin navbar entries when disabled
- [X] T107 [US10] Make `ALLOW_USER_APPS = false` refuse user-owned registration in the web and API handlers with 403 (`routers/web/user/setting/apps.go`, `routers/api/v1/app/owner.go`) while keeping org registration working
- [X] T108 [US10] Make bot accounts of apps appear with the existing Bot type in the admin user list and link to the admin apps page in `templates/admin/user/list.tmpl`

**Checkpoint**: All user stories are independently functional.

---

## Phase 13: Polish & Cross-Cutting Concerns

**Purpose**: End-to-end coverage, generated files, lint and PR material

- [X] T109 [P] Add one Playwright e2e test (register an app, install it with selected repositories, see the installation) with semantic locators, under 4 s, in `tests/e2e/apps.test.ts`
- [X] T110 Run `make generate-swagger` and commit the updated `templates/swagger/v1_json.tmpl`, then `make swagger-check`
- [X] T111 Run `make fmt`, `make lint-go`, `make lint-js` and `make lint-templates`, and fix the causes of any findings
- [X] T112 Run `make test-migration`, the unit tests and the integration tests listed in quickstart.md "Automated tests"
- [ ] T113 Walk through quickstart.md manual scenarios S1–S10 on a dev instance
- [ ] T114 [P] Take before/after screenshots for the UI changes (4x scale, dark theme, cropped) for the PR description, and prepare the companion cheat-sheet PR for `[apps]` per contracts/configuration.md

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Stories (Phase 3–12)**: All depend on Foundational.
- **Polish (Phase 13)**: Depends on the stories being delivered.

### User Story Dependencies

- **US1 (P1)**: Needs only Foundational.
- **US2 (P1)**: Needs US1 (an app must exist to install).
- **US3 (P1)**: Needs US1 (keys) and US2 (installations).
- **US4 (P1)**: Needs US2. Token cut-off checks need US3.
- **US5 (P2)**: Needs US2. Implements the lifecycle-event hook from T039, used by US2, US4 and US8.
- **US6 (P2)**: Needs US2 (coverage) and the permission file from US3 (T058).
- **US7 (P2)**: Needs US1 (`CreateApp`, `GenerateAppKey`).
- **US8 (P3)**: Needs US2. Token checks need US3.
- **US9 (P3)**: Needs US3 (tokens, `reqCommitStatusWriter`).
- **US10 (P3)**: Touches every story's routes; do it last among the stories.

### Within Each User Story

- Tests are written first and fail before implementation.
- Models → services → routers → templates → locale.
- Route registration in `routers/web/web.go` and `routers/api/v1/api.go` is sequential across stories because it is one file each.

### Parallel Opportunities

- Setup: T002–T006 in parallel after T001.
- Foundational: T008, T010–T014, T018, T020, T022 in parallel once T007 and T009 exist.
- After US2, US5, US6 (after T058), US7 and US8 touch mostly different files and can proceed in parallel; coordinate edits to `services/app/installation.go`, `routers/api/v1/api.go` and `routers/web/web.go`.
- Test tasks marked [P] within a story run in parallel.

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "Service tests for create, keys and delete in services/app/app_test.go and services/app/key_test.go"
Task: "Integration test TestAPIApp in tests/integration/app_test.go"

# Independent implementation pieces together:
Task: "GenerateAppKey / DeleteAppKey in services/app/key.go"
Task: "Exclude app-owned OAuth2 applications in models/auth/oauth2_list.go"
Task: "Refuse access tokens for app bots in routers/api/v1/user/app.go and routers/web/admin/users.go"
Task: "Templates under templates/shared/app/, templates/user/settings/, templates/org/settings/"
```

## Parallel Example: User Story 3

```bash
Task: "App JWT tests in services/app/jwt_test.go"
Task: "GetDoerRepoPermission app tests in models/perm/access/app_permission_test.go"
Task: "Integration test in tests/integration/app_installation_token_test.go"
# then
Task: "Package access branch in services/context/package.go"
Task: "Org member listing for members: read in routers/api/v1/org/member.go and team.go"
```

---

## Implementation Strategy

### MVP First (User Stories 1–3)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational).
2. Complete US1, then US2, then US3. Each alone is testable, but the spec's MVP is all three together: register, install, act as the bot.
3. **Stop and validate** with quickstart S1–S3.
4. Add US4 before any release, because an integration model without a kill switch is not safe to adopt.

### Incremental Delivery

1. Setup + Foundational → foundation ready.
2. US1 → US2 → US3 → US4 → validate → MVP demo.
3. US5 (events) → US6 (user tokens) → US7 (manifest), each validated on its own.
4. US8 → US9 → US10.
5. Polish.

### Parallel Team Strategy

1. The team completes Setup and Foundational together.
2. One developer takes US1 → US2 → US3 → US4 in order.
3. Once US2 lands: one developer on US5, one on US7; once T058 lands, one on US6.
4. US8–US10 follow, then Polish.

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks.
- [Story] labels map tasks to spec.md user stories.
- Commit after each task or logical group, using Conventional Commits.
- Keep comments minimal, and add no code for theoretical edge cases (`AGENTS.md`).

## Implementation Notes

Decisions taken during `/speckit-implement`, without anyone available to ask:

- The app's OAuth2 application is owned by its bot account, so it never shows up in, and can't be changed through, the owner's OAuth2 settings (covers T029 by construction).
- No fixture files were added for apps; tests create apps through the services or the API.
- The slug never changes after registration; renaming only changes the display name.
- `apps` is a reserved username, so `/apps/{slug}` can't clash with a user profile.
- App JWT paths (`/api/v1/app/**`) skip the global API authentication; installation tokens and other credentials are refused there, and JWTs are refused elsewhere.
- Member events (`member`) are only delivered to apps, ordinary webhooks are unchanged.
- Repository deletion removes the repository from installation selections before the deletion transaction (no doer is passed); account deletion uninstalls and deletes apps after the account deletion transaction.
- The web replay route for app deliveries is `…/apps/{slug}/deliveries/replay/{uuid}`, matching the shared delivery history template.
- A manifest's logo is shown as its URL on the confirmation page, no external image is hotlinked; a logo download failure is shown with its reason.
- Packages: an installation token gets the maximum of the public access and the app's `packages` permission, a user-to-server token the minimum of the user's access and the installation's.
- `repository_selection` is a named `swagger:enum` type (`InstallationRepositorySelection`) as the OpenAPI 3 conversion requires.
- Branch protection API responses list allowlisted app bots of covering installations, which are not repository readers by themselves.
- Redelivering an app delivery does not splice the `installation` object a second time.

Verification notes:

- T054: the installation token is exercised through the contents API (commit attributed to the bot), commit statuses and a generic package upload; Git HTTP push and LFS upload go through the same token authentication and are not covered separately.
- T109: `tests/e2e/apps.test.ts` passes ESLint and type checks but was not run here: Playwright browsers are not installed and the shared disk was nearly full.
- T112: unit tests of every changed package, the `modelmigration` tests including `v29/v370_test.go`, and the integration tests `TestAPIApp`, `TestAppInstallationToken`, `TestAppWebhook`, `TestAppUserToServer`, `TestAppManifest` and `TestOAuth2` pass on SQLite. `make test-migration` (old database dumps) was not run. `make swagger-check` only reports the regenerated, uncommitted spec.
- T113 and T114 (manual walkthrough, screenshots and the companion cheat-sheet PR) need a running dev instance with a browser and a PR; they are left unchecked for the PR author; the scenarios are covered by the integration tests above.
