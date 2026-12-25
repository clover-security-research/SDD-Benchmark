# Tasks: Gitea Apps

**Input**: Design documents from `/specs/001-gitea-apps/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but plan.md names the test files and quickstart.md defines the test commands, and AGENTS.md requires tests for behavior. Each story has the fewest tests that cover its acceptance scenarios. See Notes.

**Organization**: Tasks are grouped by user story (spec.md priorities) so each story can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: User story the task belongs to (US1 to US8). Setup, Foundational and Polish tasks have no story label.
- Field citations use the form `data-model.md` `Entity.field`. Their constraints are defined there.

## Path Conventions

Single Go application (`models/`, `services/`, `routers/`, `modules/`, `templates/`, `web_src/`, `tests/`) as in plan.md, Project Structure. `NEW` and `CHANGED` follow plan.md.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Read the rules that apply and prepare the shared configuration and test scaffolding

- [ ] T001 Read `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/testing.md`, `docs/development.md` and `docs/guidelines-refactoring.md` before any code change (AGENTS.md, plan.md Constitution Check)
- [ ] T002 [P] Complete the GitLab prior-art check and record it in `specs/001-gitea-apps/research.md` (Prior art); update the Design decisions in `specs/001-gitea-apps/plan.md` if a decision in R1 to R12 changes
- [ ] T003 [P] Add the `[apps]` section in `modules/setting/app.go` with keys ENABLED (default true), USER_REGISTRATION (default true), INSTALLATION_TOKEN_LIFETIME (default and maximum 1 hour), USER_TOKEN_LIFETIME (8 hours access, 30 days refresh), MAX_APPS_PER_OWNER (default 100), MAX_LOGO_SIZE (default 1 MB, written as `1024 * 1024`) (FR-037, plan.md Storage)
- [ ] T004 [P] Document every `[apps]` key from T003 with its default in `custom/conf/app.example.ini` (plan.md Source Code; cheat sheet is a companion PR)
- [ ] T005 [P] Create `models/app/main_test.go` with the test fixture setup used by `models/perm/access/main_test.go`
- [ ] T006 [P] Create `services/app/main_test.go` with the same fixture setup as T005

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Persistence, shared models, the bot identity rule, audit actions and the feature gate. No user story can start until this phase is complete.

**CRITICAL**: No user story work can begin until this phase is complete

- [ ] T007 Create `modelmigration/v29/v370.go` creating tables `app`, `app_key`, `app_installation`, `app_installation_repository`, `app_installation_token`, `app_manifest_code`, `app_check_run`, `user_authorization`, and adding nullable unique `oauth2_application.app_id`; declare indexes as listed in data-model.md Indexes; register it in `modelmigration/migrations.go` after v369
- [ ] T008 [P] Create `modelmigration/v29/v370_test.go` upgrade test following `modelmigration/v29/v369_test.go`
- [ ] T009 Create `modelmigration/v29/v371.go` adding nullable indexed `hook_task.installation_id`; register it in `modelmigration/migrations.go`
- [ ] T010 [P] Create `modelmigration/v29/v371_test.go` upgrade test following `modelmigration/v29/v369_test.go`
- [ ] T011 [P] Create `models/app/app.go` with the App struct, its XORM tags and indexes (unique `slug`, unique `bot_user_id`, index `owner_id`) and the slug rule. Constrained fields: data-model.md `App.slug`, `App.name`, `App.homepage_url`, `App.webhook_url`, `App.callback_urls`, `App.visibility`, `App.webhook_secret` (encrypted like other webhook secrets), `App.logo_avatar_hash`, `App.bot_user_id`, `App.oauth2_application_id`, `App.suspended_by_admin`, `App.suspended_by_owner_state`
- [ ] T012 [P] Create `models/app/app_key.go` with the AppKey struct and indexes (unique `(app_id, fingerprint)`). Constrained fields: data-model.md `AppKey.fingerprint`, `AppKey.active`, `AppKey.public_key_pem`, `AppKey.last_used_unix`
- [ ] T013 [P] Create `models/app/installation.go` with the AppInstallation struct and indexes (unique `(app_id, account_id)`, index `account_id`). Constrained fields: data-model.md `AppInstallation.account_id`, `AppInstallation.all_repositories`, `AppInstallation.approved_permissions`, `AppInstallation.approved_events`, `AppInstallation.suspended`, `AppInstallation.installer_id`
- [ ] T014 [P] Create `models/app/installation_repository.go` with the AppInstallationRepository struct and indexes (unique `(installation_id, repo_id)`, index `repo_id`). Constrained fields: data-model.md `AppInstallationRepository.installation_id`, `AppInstallationRepository.repo_id`
- [ ] T015 [P] Create `models/app/installation_token.go` with the AppInstallationToken struct and indexes (unique `token_hash`, index `installation_id`). Constrained fields: data-model.md `AppInstallationToken.token_hash`, `AppInstallationToken.repository_ids`, `AppInstallationToken.permissions`, `AppInstallationToken.expires_unix`, `AppInstallationToken.revoked`. Set the token-row retention to 30 days after expiry as a named constant with a comment giving the audit reason (A-8)
- [ ] T016 [P] Create `models/app/manifest_code.go` with the AppManifestCode struct and indexes (unique `code_hash`). Constrained fields: data-model.md `AppManifestCode.code_hash`, `AppManifestCode.expires_unix`, `AppManifestCode.used`, `AppManifestCode.app_id`
- [ ] T017 [P] Create `models/app/check_run.go` with the AppCheckRun struct and indexes (index `(repo_id, commit_sha)`). Constrained fields: data-model.md `AppCheckRun.status`, `AppCheckRun.conclusion`, `AppCheckRun.name`
- [ ] T018 [P] Create `models/app/user_authorization.go` with the UserAuthorization struct and indexes (unique `(app_id, user_id)`). Constrained fields: data-model.md `UserAuthorization.app_id`, `UserAuthorization.user_id`, `UserAuthorization.grant_id`
- [ ] T019 [P] Create `models/app/permission.go` with the permission categories (metadata, contents, issues, pull requests, commit statuses and checks, releases, packages, organization members) and levels (`none`, `read`, `write`), metadata always `read`, and a validator for the JSON map. Constrained field: data-model.md `App.permissions`
- [ ] T020 [P] Create `models/app/event.go` with the 12 subscribable events (push, create, delete, pull request, pull request review, issues, issue comment, release, commit status, check run, repository, member), their webhook event names, the lifecycle event names, and a validator for the events list. Constrained field: data-model.md `App.events`
- [ ] T021 [P] Create `models/app/permission_mapping.go` with the category-to-repository-unit table from research.md R7 as code, not data
- [ ] T022 [P] Relax the username character rule for `UserTypeBot` only in `models/user/user.go` (the `validation.IsValidUsername` call near line 688) so `<slug>[bot]` is accepted; all other user types keep the existing rule (research.md R1). Add the test case to `models/user/user_test.go`
- [ ] T023 [P] Add a bot-account constructor in `models/user/user_system.go` that creates a `UserTypeBot` user with the login `<slug>[bot]`, no password, no sign-in, and no seat (FR-005)
- [ ] T024 [P] Register audit actions with `define()` in `models/audit/action.go` for app create, update and delete; key create and delete; installation create, delete, suspend, unsuspend and selection change; installation token create; manifest exchange (FR-036)
- [ ] T025 [P] Add the app link (`app_id`, nullable, unique) to the OAuth2Application struct in `models/auth/oauth2.go` (data-model.md Existing rows touched; research.md R2)
- [ ] T026 [P] Add the `installation_id` field to the HookTask struct in `models/webhook/hooktask.go` (data-model.md `hook_task.installation_id`, nullable and indexed, matching T009)
- [ ] T027 [P] Create `routers/web/app/routes.go` and `routers/api/v1/app/routes.go` with a middleware that returns 404 for all app routes and pages when `[apps] ENABLED` is false (FR-037). Mounting happens in the story phases

**Checkpoint**: Foundation ready. Models, migrations, bot identity, audit and the feature gate exist. User story work can now begin.

---

## Phase 3: User Story 1 - Register an app and install it on selected repositories (Priority: P1) 🎯 MVP

**Goal**: A signed-in user registers an app and its bot account is created. An organization owner reviews the permissions and installs the app on all repositories or a selection.

**Independent Test**: Register an app as a user, install it on an organization with a two-repository selection, and confirm the install screen lists the requested permissions in plain language and the installation covers exactly those two repositories.

### Tests for User Story 1 ⚠️

- [ ] T028 [P] [US1] In `services/app/app_test.go`, add TestAppRegistration: the bot is named `<slug>[bot]`, registration over `MAX_APPS_PER_OWNER` is refused with a message naming the limit, and registration is refused when user registration is disabled (FR-001, edge case). Cite data-model.md `App.bot_user_id`
- [ ] T029 [P] [US1] In `models/app/app_test.go`, add TestAppSlug: 1 to 39 characters, lowercase letters, digits and hyphens, no leading or trailing hyphen (data-model.md `App.slug`)
- [ ] T030 [P] [US1] In `services/app/installation_test.go`, add TestInstallationCoverage: "all repositories" covers a new repository, "selected" does not, and a repository of another owner is never covered (research.md R6). Cite data-model.md `AppInstallation.all_repositories` and `AppInstallationRepository.repo_id`
- [ ] T031 [P] [US1] In `tests/integration/app_install_test.go`, add TestAppInstallationFlow (under 2 s on SQLite): register, install on an organization with a two-repository selection, and confirm a third repository is not covered

### Implementation for User Story 1

- [ ] T032 [US1] In `services/app/app.go`, add CreateApp: in `db.WithTx` create the bot user (T023), the oauth2 application row (T025) and the App row; enforce `MAX_APPS_PER_OWNER` and the user-registration setting; record audit (FR-001, FR-002, FR-005). Constrained fields: data-model.md `App.slug`, `App.name` (trimmed), `App.visibility`, `App.homepage_url`, `App.webhook_url`, `App.callback_urls`, `App.webhook_secret`
- [ ] T033 [US1] In `services/app/app.go`, add DeleteApp: in one transaction remove the app, keys, installations, selections, tokens, check runs, the oauth2 row and the bot account, then record audit (data-model.md State transitions)
- [ ] T034 [US1] In `services/app/token.go`, add the installation coverage helper: an installation covers a repository when the repository owner is the installation account and the installation selects all repositories or the repository is in its selection (research.md R6). Cite data-model.md `AppInstallationRepository.repo_id`
- [ ] T035 [US1] In `services/app/installation.go`, add InstallApp in `db.WithTx`: refuse a private app unless the account is the app owner, accept any public app, require a selection (`all` or `selected`), refuse a second installation on the same account, insert selection rows, record audit (FR-012, FR-013). Cite data-model.md `AppInstallation.account_id`, `AppInstallation.all_repositories`, `AppInstallation.installer_id`
- [ ] T036 [US1] Create `modules/structs/app.go` with request and response structs for apps and installations, and register them in `routers/api/v1/swagger/app.go` (FR-038)
- [ ] T037 [US1] Create `routers/api/v1/app/app_management.go` with `POST /user/apps`, `POST /orgs/{org}/apps` (201; 422 naming the limit), and `DELETE /apps/{slug}` (204), each with swagger comments
- [ ] T038 [US1] Create `routers/api/v1/app/installations.go` with `GET` and `POST` on `/user/installations` and `/orgs/{org}/installations` (201 on install; `repository_selection` required), each with swagger comments
- [ ] T039 [US1] Mount the routes from T037 and T038 in `routers/api/v1/api.go` behind the gate from T027
- [ ] T040 [US1] Create `routers/web/user/setting/apps.go` with the list and the registration form (FR-002: name, homepage, description, webhook URL and secret, callback URLs, permissions, events, visibility) and templates `templates/user/settings/apps.tmpl` and `templates/user/settings/apps_new.tmpl`, next to `templates/user/settings/applications_oauth2.tmpl` as prior art
- [ ] T041 [US1] Create `routers/web/org/setting_apps.go` and `templates/org/settings/apps.tmpl`, reusing the form from T040 for organization-owned apps
- [ ] T042 [US1] Create `routers/web/app/settings.go` and `templates/app/settings.tmpl` showing the bot account `<slug>[bot]`, the App ID and the client credentials. Cite data-model.md `App.oauth2_application_id`
- [ ] T043 [US1] Hide the OAuth2 rows that belong to an app from the existing user OAuth2 applications list (research.md R2 side effect)
- [ ] T044 [US1] Add plain-language labels for permissions, events, visibility and the install screen to `options/locale/locale_en-US.json` only (AGENTS.md)
- [ ] T045 [US1] Create `routers/web/app/install.go` and `templates/app/install.tmpl`: list every permission and event in plain language (T044), require "All repositories" or "Selected repositories" before the install completes (FR-013), limit the repository picker to the account's repositories, and show the refusal for a private app installed elsewhere (FR-012)
- [ ] T046 [US1] Create `routers/web/app/directory.go` and `templates/app/directory.tmpl` listing public apps only. Cite data-model.md `App.visibility`
- [ ] T047 [US1] Mount the web routes for T040 to T046 in `routers/web/web.go` behind the gate from T027
- [ ] T048 [P] [US1] Make `<slug>[bot]` names route and render correctly: escape brackets in the profile route, avatar URLs and the user-link template (research.md R1, open detail)
- [ ] T049 [US1] Add the install happy path to `tests/e2e/apps.test.ts` with semantic locators and no fixed sleeps (quickstart.md section 6)

**Checkpoint**: User Story 1 works on its own. Apps can be registered and installed on a selection.

---

## Phase 4: User Story 2 - App authenticates and acts as its bot account (Priority: P1)

**Goal**: The app signs a JWT with its key, obtains one-hour installation tokens that act as the bot account, and can narrow them. Tokens work on the REST API, Git over HTTP, LFS and packages, and are checked on every request.

**Independent Test**: Obtain an installation token, create an issue through the API with it, confirm the author is the bot account, confirm the token is refused on a repository outside the selection, then revoke it and confirm it stops working.

### Tests for User Story 2 ⚠️

- [ ] T050 [P] [US2] In `services/auth/app_jwt_test.go`, add TestAppJWT: `iss` must identify the app, `kid` must be an active key of that app, `exp - iat` above 10 minutes is refused, 60 seconds of skew is accepted, a deleted key is refused at once, and Basic and session auth are refused on app routes (FR-006, FR-004). Cite data-model.md `AppKey.fingerprint` and `AppKey.active`
- [ ] T051 [P] [US2] In `models/app/permission_mapping_test.go`, add TestPermissionMapping with one case per category (research.md R7)
- [ ] T052 [P] [US2] In `services/app/token_test.go`, add TestInstallationTokenNarrowing: narrowing a repository list or permission set is accepted, widening is refused with a 422 naming the category, an unselected repository is refused, the token lives at most one hour, and the effective permissions are the app permissions intersected with the approved snapshot (FR-008, FR-009, research.md R5). Cite data-model.md `AppInstallation.approved_permissions`, `AppInstallationToken.permissions`, `AppInstallationToken.repository_ids`, `AppInstallationToken.expires_unix`
- [ ] T053 [P] [US2] In `tests/integration/app_token_test.go`, add TestAppInstallationTokenRevocation (under 2 s): create an issue as the bot, get 404 on an unselected repository, revoke, and confirm the next request is refused. Cite data-model.md `AppInstallationToken.revoked`
- [ ] T054 [P] [US2] In `tests/integration/app_token_surfaces_test.go`, add TestAppTokenSurfaceScope: Git over HTTP, LFS and the package registry each refuse repositories outside the token's selection and permissions (SC-004, FR-010)

### Implementation for User Story 2

- [ ] T055 [US2] Create `services/auth/app_jwt.go`: the auth method for app-level routes only. It verifies RS256, `iss` = app ID, `kid` = fingerprint of an active key of that app, `exp - iat` ≤ 10 minutes, 60 seconds of skew, and updates `AppKey.last_used_unix`. Cite data-model.md `AppKey.last_used_unix`
- [ ] T056 [US2] Create `services/auth/app_token.go`: the auth method for installation tokens. It checks the fixed prefix without a database query, looks up `AppInstallationToken.token_hash`, refuses a revoked or expired row, a suspended installation (`AppInstallation.suspended`), a suspended app (`App.suspended_by_admin`, `App.suspended_by_owner_state`), with 403 messages that name the suspension (contracts/rest-api.md)
- [ ] T057 [US2] In `models/user/user_system.go`, add the constructor for an installation-token doer that carries the bot user, installation ID and app ID
- [ ] T058 [US2] In `models/user/user_extdata.go`, add the credential kind for installation tokens and the app identity in ExtDoerData (research.md R8)
- [ ] T059 [US2] Register the two auth methods in `services/auth` and in `buildAuthGroup` in `routers/api/v1/api.go`: the app JWT method only on `/app` routes, the installation-token method on the API group
- [ ] T060 [US2] In `models/perm/access/repo_permission.go`, add the installation-token branch to `GetDoerRepoPermission` that maps categories to units through `models/app/permission_mapping.go` (T021), following the deploy-key branch
- [ ] T061 [US2] In `models/repo/repo_list.go`, make `DoerTokenAllowsRepo` honour the narrowed list in `AppInstallationToken.repository_ids`
- [ ] T062 [US2] Create `services/app/key.go` with GenerateKey (RSA 2048, PKCS#1 PEM, fingerprint, only the public key stored, at most two active keys per app) and DeleteKey (sets `active` false in the same transaction, takes effect at once), with audit (FR-003, FR-004). Cite data-model.md `AppKey.fingerprint`, `AppKey.active`, `AppKey.public_key_pem`
- [ ] T063 [US2] In `services/app/token.go`, add IssueToken: compute permissions as app permissions intersected with `AppInstallation.approved_permissions`, apply the narrowing rules of FR-009, set expiry to the smaller of `INSTALLATION_TOKEN_LIFETIME` and one hour, generate a random token with the fixed prefix, store only its SHA-256, and audit the installation, repository count and permissions (FR-008, FR-036). Cite data-model.md `AppInstallationToken.token_hash`, `AppInstallationToken.permissions`, `AppInstallationToken.repository_ids`, `AppInstallationToken.expires_unix`
- [ ] T064 [US2] In `services/app/token.go`, add RevokeToken, effective on the next request, with audit (FR-011)
- [ ] T065 [US2] Create `routers/api/v1/app/keys.go` with `POST /apps/{slug}/keys` (201, private key returned once) and `DELETE /apps/{slug}/keys/{fingerprint}` (204), each with swagger comments (contracts/rest-api.md)
- [ ] T066 [US2] Create `routers/api/v1/app/app_installations.go` with `GET /app`, `GET /app/installations` (paginated, `X-Total-Count`), `GET /app/installations/{installation_id}` and `POST /app/installations/{installation_id}/access_tokens` (201; 404 for another app's installation; 422 naming the category). Each route gets swagger comments
- [ ] T067 [US2] Create `routers/api/v1/app/token.go` with `DELETE /installation/token` (204), authenticated with the installation token
- [ ] T068 [US2] In `routers/web/app/settings.go` and `templates/app/settings_keys.tmpl`, add key generation and deletion. The private key is shown once, each key shows its fingerprint (FR-003)
- [ ] T069 [US2] In `routers/web/githttp.go` and the LFS routes, accept installation tokens before Basic auth in the auth group of `routers/web/web.go` (FR-010)
- [ ] T070 [US2] In `routers/api/packages/api.go`, accept installation tokens on the package routes (FR-010)
- [ ] T071 [US2] Run `make generate-swagger` after the API changes in T065 to T067 and commit the regenerated spec

**Checkpoint**: User Stories 1 and 2 both work. An app can authenticate, mint narrowed tokens and act as its bot account on every surface.

---

## Phase 5: User Story 3 - Owner suspends or uninstalls an app at once (Priority: P1)

**Goal**: An owner or site administrator can stop an app's access to an account immediately, and restore it. Uninstalling removes the installation.

**Independent Test**: With a valid installation token and events flowing, suspend the installation and confirm the token is refused, no events are delivered and no new token can be issued. Then unsuspend and confirm access returns.

### Tests for User Story 3 ⚠️

- [ ] T072 [P] [US3] In `tests/integration/app_suspension_test.go`, add TestAppInstallationSuspension (under 2 s): the token is refused on the next request, a new token is refused, uninstall removes all access, and unsuspend restores access (FR-015, FR-016). Cite data-model.md `AppInstallation.suspended`
- [ ] T073 [P] [US3] In `services/app/installation_test.go`, add TestInstallationSelectionChange: removing a repository from a selection removes its coverage at the next request (edge case). Cite data-model.md `AppInstallationRepository.installation_id`

### Implementation for User Story 3

- [ ] T074 [US3] In `services/app/installation.go`, add SetSuspended (in a transaction, with audit). Suspending stops token issuance and delivery; unsuspending restores both (FR-014, FR-015)
- [ ] T075 [US3] In `services/app/installation.go`, add UpdateSelection: switch between all and selected, add and remove repositories in a transaction, record audit (FR-014)
- [ ] T076 [US3] In `services/app/installation.go`, add Uninstall: delete the installation, its selection rows and its tokens in one transaction, with the same immediate effect as suspension and audit (FR-016)
- [ ] T077 [US3] Create `routers/api/v1/app/installation_management.go` with `PATCH /installations/{installation_id}`, `PUT` and `DELETE /installations/{installation_id}/suspended`, and `DELETE /installations/{installation_id}`, each checking the caller is an owner of the account, with swagger comments
- [ ] T078 [US3] In `routers/web/user/setting/apps.go` and `routers/web/org/setting_apps.go`, add the installations page to change the selection, suspend, unsuspend and uninstall, with a confirmation step; templates under `templates/user/settings/` and `templates/org/settings/`
- [ ] T079 [US3] Create `routers/web/admin/apps.go` and `templates/admin/apps.tmpl` to list apps and suspend or unsuspend them instance-wide (FR-017). Cite data-model.md `App.suspended_by_admin`. Add a link in the admin navigation
- [ ] T080 [US3] In `services/user/user.go`, set `App.suspended_by_owner_state` on apps owned by a user when the account is deactivated or deleted (A-12). This release does not transfer ownership automatically
- [ ] T081 [US3] Run `make generate-swagger` after the API changes in T077

**Checkpoint**: User Stories 1 to 3 work. Owners can stop and restore an app at once.

---

## Phase 6: User Story 4 - Create a fully configured app from a manifest (Priority: P2)

**Goal**: A developer's site submits a manifest. The user confirms on a preview page, and the developer exchanges a single-use code for the credentials and key.

**Independent Test**: Submit a valid manifest, confirm the app is created only after confirmation, exchange the code once for credentials, and confirm the second exchange fails.

### Tests for User Story 4 ⚠️

- [ ] T082 [P] [US4] In `services/app/manifest_test.go`, add TestManifestCodeExchange: a code is single-use, refused after 10 minutes, and an unknown, used or expired code is refused with the same message. Two concurrent exchanges produce exactly one success (FR-030, edge case). Cite data-model.md `AppManifestCode.code_hash`, `AppManifestCode.expires_unix`, `AppManifestCode.used`
- [ ] T083 [P] [US4] In `services/app/logo_test.go`, add TestLogoFetch with an `httptest` server: five redirects are followed, a sixth is refused, a timeout after 10 seconds is refused, a response over 1 MB is refused, a non-image is refused, and each field error carries the HTTP status, content type and first 2 KB (FR-031, FR-032). Cite data-model.md `App.logo_avatar_hash`
- [ ] T084 [P] [US4] In `tests/integration/app_manifest_test.go`, add TestAppManifestFlow (under 2 s): submit, see the confirmation page, confirm that no app exists before confirmation, confirm and receive the redirect with a code, exchange once, and fail on the second exchange (FR-028 to FR-030)

### Implementation for User Story 4

- [ ] T085 [US4] Create `services/app/manifest.go` with ParseManifest. It validates the fields of contracts/manifest-flow.md, reports each problem next to its field, derives the slug and asks for another one if it is taken (no silent choice). `name` is 1 to 64 characters after trimming (a narrowing of data-model.md `App.name`). Also cite data-model.md `App.homepage_url`, `App.webhook_url`, `App.callback_urls`, `App.permissions`, `App.events`, `App.visibility`
- [ ] T086 [US4] Create `services/app/logo.go` with FetchLogo: use `egress.NewSecurityPolicy("app-logo")` from `modules/egress/policies.go`, follow at most five redirects, time out after 10 seconds, cap the body at `MAX_LOGO_SIZE`, decode and resize to 256×256 with `golang.org/x/image`, store with the avatar storage in `modules/avatar`, and refuse private targets with a message that names `[security] ALLOWED_HOST_LIST` (research.md R11). Cite data-model.md `App.logo_avatar_hash`
- [ ] T087 [US4] In `services/app/manifest.go`, add ConfirmManifest in `db.WithTx`: create the app through CreateApp (T032) and an AppManifestCode row holding the SHA-256 of a random code and an expiry 10 minutes out. Nothing is created before the user confirms (FR-028, FR-029). Cite data-model.md `AppManifestCode.app_id`, `AppManifestCode.code_hash`, `AppManifestCode.expires_unix`
- [ ] T088 [US4] In `services/app/manifest.go`, add ExchangeCode: one conditional `UPDATE` where `used = false` and `expires_unix > now` (exactly one exchange wins). In the same transaction call GenerateKey (T062) and return the App ID, client ID and secret, webhook secret and the private key. The private key is returned only here and is never stored (FR-030). Audit the exchange. Cite data-model.md `AppManifestCode.used`
- [ ] T089 [US4] Create `routers/web/app/manifest.go`: the submit handler stores the manifest in the web session, the confirmation page shows the app as it will be created, and the confirm handler redirects to `redirect_url` with `code`. An expired session goes back to the manifest page (contracts/manifest-flow.md, failure states)
- [ ] T090 [US4] Create `templates/app/manifest_confirm.tmpl` with field-level error messages next to the offending field, including the logo's HTTP status, content type and first 2 KB
- [ ] T091 [US4] Create `routers/api/v1/app/manifest.go` with `POST /app-manifests/{code}/conversions`, the unauthenticated exchange endpoint (201). Used, expired and unknown codes get the same refusal. Add swagger comments
- [ ] T092 [US4] Wire the logo field through FetchLogo (T086) in the registration form (T040) and the settings page (T042). The app directory (T046) links only to the stored avatar, never to the third-party address (FR-031)
- [ ] T093 [US4] Add the manifest conversion response struct to `modules/structs/app.go` and register it in `routers/api/v1/swagger/app.go`
- [ ] T094 [US4] Add the manifest happy path to `tests/e2e/apps.test.ts` (under 4 s, semantic locators)
- [ ] T095 [US4] Run `make generate-swagger` after the API changes in T091 and T093

**Checkpoint**: User Stories 1 to 4 work. A developer can create a fully configured app from a manifest.

---

## Phase 7: User Story 5 - Receive one event stream for all installations (Priority: P2)

**Goal**: An app subscribes to events once. Each event is delivered once per covered installation with an `installation` object, signed with the webhook secret. The owner can see and redeliver recent deliveries.

**Independent Test**: Subscribe an app to push and issues, install it on two organizations, push in each, and confirm two signed deliveries with the right installation IDs. Redeliver one and confirm it appears in the history.

### Tests for User Story 5 ⚠️

- [ ] T096 [P] [US5] In `services/webhook/app_test.go`, add TestAppEventSelection: only subscribed events are sent, only covered installations are sent to, suspended installations and apps are excluded, an app with no webhook URL is excluded, and lifecycle events are sent regardless of subscription (FR-023, FR-026). Cite data-model.md `App.events`, `App.webhook_url`
- [ ] T097 [P] [US5] In `tests/integration/app_webhook_fanout_test.go`, add TestAppWebhookFanout (under 2 s): two signed deliveries with the correct `installation.id`, no delivery for an unsubscribed event, and a redelivery that appears in the history (SC-005). Cite data-model.md `hook_task.installation_id`

### Implementation for User Story 5

- [ ] T098 [US5] In `modules/webhook/type.go`, add the lifecycle event types `installation` (actions created, deleted, suspend, unsuspend) and `installation_repositories` (actions added, removed)
- [ ] T099 [US5] In `services/webhook/webhook.go`, extend PrepareWebhooks with the app fan-out: for each active installation of an active app that covers the repository and subscribes to the event, create one HookTask with `installation_id`. Lifecycle events are always queued. Cite data-model.md `AppInstallation.suspended`, `App.suspended_by_admin`, `App.suspended_by_owner_state`
- [ ] T100 [US5] In `services/webhook/deliver.go`, send app tasks to the app's webhook URL with the secret from `App.webhook_secret`, add the `installation` object (ID and account) to the payload (FR-024), sign with the existing `addDefaultHeaders` (FR-025), and record a refusal reason for a suspended installation instead of sending
- [ ] T101 [US5] In the installation and app functions of `services/app/installation.go` (T074 to T076) and `services/app/app.go`, queue the lifecycle events on create, delete, suspend, unsuspend and repository selection changes (FR-026)
- [ ] T102 [US5] Create `routers/web/app/deliveries.go` and `templates/app/deliveries.tmpl` listing recent deliveries with their outcome, with a redeliver action that calls `models/webhook/hooktask.go` `ReplayHookTask` (contracts/webhook-deliveries.md)

**Checkpoint**: User Stories 1 to 5 work. An app receives one event stream for all of its installations.

---

## Phase 8: User Story 6 - Act for a signed-in user through an app (Priority: P2)

**Goal**: An app signs users in through the standard flow. The user token reaches only repositories the user can read and an installation covers. Writes are limited to the lower of the two permissions, and content shows a "via <app>" badge.

**Independent Test**: As a user who reads one covered repository and not another, sign in through the app, confirm only the first is visible, create a release, and confirm the author is the user with the "via" badge.

### Tests for User Story 6 ⚠️

- [ ] T103 [P] [US6] In `services/app/user_access_test.go`, add TestUserTokenEffectivePermission across read, write and no-access combinations of user and installation grant. Repositories that are not covered or not readable are not visible (SC-006, FR-020, FR-021)
- [ ] T104 [P] [US6] In `tests/integration/app_user_token_test.go`, add TestAppUserTokenRelease (under 2 s): the visible repositories are limited, the release shows the "via" badge, a write the installation grants only as read is refused, and a refresh within 30 days succeeds (FR-019, FR-022)

### Implementation for User Story 6

- [ ] T105 [US6] In `models/perm/access/repo_permission.go`, add the user-token branch to `GetDoerRepoPermission`: covered and readable repositories only, with the effective permission equal to the lower of the user's permission and the installation grant (FR-020, FR-021, A-4)
- [ ] T106 [US6] In `models/repo/repo_list.go`, extend the user-token coverage in `DoerTokenAllowsRepo` so an app user token also requires coverage by an installation of the app
- [ ] T107 [US6] In `models/user/user_extdata.go` and `services/auth/oauth2.go`, carry the app identity on user tokens issued to an app's OAuth2 application (research.md R8)
- [ ] T108 [US6] In `routers/web/auth/oauth2_provider.go`, use 8 hours for access tokens and 30 days for refresh tokens on app-linked clients, keep the existing `[oauth2]` values for other applications (A-14), and upsert the UserAuthorization row on approval. Cite data-model.md `UserAuthorization.app_id`, `UserAuthorization.user_id`, `UserAuthorization.grant_id`
- [ ] T109 [US6] Persist the app ID on content created with a user token (issues, comments, releases, reviews) with a nullable column in a new migration `modelmigration/v29/v372.go`, registered in `modelmigration/migrations.go`. Decision: see Notes on commits
- [ ] T110 [US6] Render the "via <app>" badge in the author display of issues, comments, releases and reviews, reading the column from T109 (FR-022)

**Checkpoint**: User Stories 1 to 6 work. Apps can act for users within the lower of both permissions.

---

## Phase 9: User Story 7 - Change an app and see the change reviewed (Priority: P2)

**Goal**: Permission and event changes notify every installation owner, and the owner must accept an increase before it applies. Other changes notify nobody.

**Independent Test**: Add a permission to an installed app and confirm the installation owner gets a notification listing the change and the installation page marks it "Updated". Change only the name and confirm nobody is notified.

### Tests for User Story 7 ⚠️

- [ ] T111 [P] [US7] In `services/app/change_test.go`, add TestAppChangeDetection: a permission or event change is detected, and changes to name, description, logo, homepage or webhook settings alone are not (FR-027). Cite data-model.md `App.permissions`, `App.events`
- [ ] T112 [P] [US7] In `tests/integration/app_change_notify_test.go`, add TestAppPermissionChangeNotification (under 2 s): every installation owner is notified in-app and by email, the installation page marks the line "Updated", and a name-only change notifies nobody (SC-008)

### Implementation for User Story 7

- [ ] T113 [US7] In `models/activities/notification.go`, add a notification source type for app installations (plan.md, research.md R13)
- [ ] T114 [US7] In `services/app/app.go`, add UpdateApp: save the settings, compare the permissions and events JSON with the stored ones, and notify installation owners only on a change to either. Refuse switching an app to private while it is installed on another account, and name those accounts in the error (decision, see Notes). Cite data-model.md `App.visibility`
- [ ] T115 [US7] Create `services/mailer/mail_app.go` and `templates/mail/app/` with the permission-change email, sent through the existing notifier in `services/notify` (A-9)
- [ ] T116 [US7] In `services/app/installation.go`, add AcceptUpdate: the owner accepts the current permissions and events, which sets `AppInstallation.approved_permissions` and `approved_events` (research.md R5, FR-027). Cite data-model.md `AppInstallation.approved_events`
- [ ] T117 [US7] Add the settings form for name, description, homepage, logo, webhook URL and secret, callback URLs, permissions, events and visibility in `routers/web/app/settings.go` and `templates/app/settings*.tmpl`, and `PATCH /apps/{slug}` in `routers/api/v1/app/app_management.go` (FR-002, FR-027). Cite data-model.md `App.homepage_url`, `App.webhook_url`, `App.logo_avatar_hash`
- [ ] T118 [US7] On the installation pages from T078 and the installation page in `templates/app/`, mark changed permission and event lines "Updated" and add the accept action
- [ ] T119 [US7] Run `make generate-swagger` after the API changes in T117

**Checkpoint**: User Stories 1 to 7 work. Silent permission increases are no longer possible.

---

## Phase 10: User Story 8 - Repository admins see and request apps; bots take part in protection rules (Priority: P3)

**Goal**: Repository admins see covering installations and can request an app. Bot accounts can be on protected-branch allowlists. Apps with checks permission can post statuses and check runs, which can be required.

**Independent Test**: Add an installed app's bot to a protected branch's push allowlist and confirm the app can push. Have an app with status and check permission post a status and a check run, and confirm the check can be made required.

### Tests for User Story 8 ⚠️

- [ ] T120 [P] [US8] In `tests/integration/app_protection_test.go`, add TestAppBotProtectedBranchPush (the bot on a push allowlist pushes successfully) and TestAppCheckRunRequired (a check run appears on the commit and its name is accepted as a required check). Cite data-model.md `AppCheckRun.status`, `AppCheckRun.conclusion`

### Implementation for User Story 8

- [ ] T121 [US8] Create `routers/web/repo/app.go` and `templates/repo/settings/apps.tmpl`: the repository Apps tab lists the installations that cover the repository (FR-018)
- [ ] T122 [US8] In `services/app/installation.go`, add RequestInstall: a repository admin's request notifies the account owners in-app and by email (FR-018, A-9)
- [ ] T123 [US8] Include bot accounts of apps installed on the repository owner in the user search used by protected-branch push, merge and bypass allowlists (FR-033)
- [ ] T124 [US8] Create `services/app/check_run.go` with create and update of check runs. The status moves through queued, in_progress and completed, and a conclusion is set when completed. Writing requires commit statuses and checks write permission (FR-034). Cite data-model.md `AppCheckRun.status`, `AppCheckRun.conclusion`, `AppCheckRun.name`
- [ ] T125 [US8] Create the check-run endpoints in `routers/api/v1/repo/` (`POST` and `PATCH /repos/{owner}/{repo}/check-runs`, `GET /repos/{owner}/{repo}/commits/{ref}/check-runs`) with swagger comments (FR-034, annotations deferred per A-1)
- [ ] T126 [US8] Confirm the existing commit status endpoint accepts installation tokens with commit status write permission (FR-034) through the branch added in T060
- [ ] T127 [US8] Show check runs next to commit statuses on the commit page, and let their names be selected in `StatusCheckContexts` in `models/git/protected_branch.go` as required checks (research.md R12)
- [ ] T128 [US8] Run `make generate-swagger` after the API changes in T125

**Checkpoint**: All user stories work independently.

---

## Phase N: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span the stories

- [ ] T129 [P] Add the current year (2026) to the copyright header of each new `.go` file under `models/app`, `services/app`, `services/auth`, `routers/api/v1/app`, `routers/web/app` and `modelmigration/v29`
- [ ] T130 Run `make fmt`, then `make lint-go`, `make lint-js`, `make lint-css` and `make lint-templates`, and fix the causes rather than disabling linters
- [ ] T131 Run `make generate-swagger`, `make swagger-validate` and `make swagger-check`, and confirm no diff after a second run
- [ ] T132 Run `make test-backend` and `make test-migration`
- [ ] T133 Run each integration test named in T031, T053, T054, T072, T084, T097, T104, T112 and T120 with `make test-integration#<TestName>` and confirm each is under 2 seconds
- [ ] T134 Check that the indexes declared on the models match the Indexes section of data-model.md, because `SyncAllTables` drops undeclared indexes
- [ ] T135 Check that every FR-036 event is recorded in the audit log by a test or manual run
- [ ] T136 [P] Review new comments for narration, short and same-line; check sizes are written as multiplications (`64 * 1024`); check TS uses `!` where the value always exists (AGENTS.md)
- [ ] T137 Run the manual validation in quickstart.md section 5 and the e2e run in section 6 with `GITEA_TEST_E2E_FLAGS='tests/e2e/apps.test.ts' make test-e2e`. Record each result, including any failure
- [ ] T138 Confirm the `[apps]` keys appear only in `custom/conf/app.example.ini` in this PR; the cheat sheet is a companion PR

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories
- **User Stories (Phase 3 to 10)**: Depend on Foundational. US2 needs the installations from US1. US3 needs US1 and US2. US5 needs US1 and US3 (lifecycle events in the installation functions). US6 needs US2. US7 needs US1 and US2. US8 needs US1 and US2
- **Polish (Phase N)**: Depends on the stories that are in scope

### User Story Dependencies

- **US1 (P1)**: After Foundational. No story dependencies
- **US2 (P1)**: After US1 (installations and coverage)
- **US3 (P1)**: After US1 and US2 (token auth and selection)
- **US4 (P2)**: After US1 (CreateApp, key generation from US2)
- **US5 (P2)**: After US1, US2 and US3 (lifecycle calls)
- **US6 (P2)**: After US2 (coverage and token branches)
- **US7 (P2)**: After US1 and US2
- **US8 (P3)**: After US1 and US2

### Within Each User Story

- Tests are written first and must fail before the implementation
- Services before routers, routers before templates
- Story complete before moving to the next priority

### Parallel Opportunities

- Setup T002 to T006 run in parallel
- Foundational model files T011 to T027 run in parallel. The migrations T007 and T009 are sequential, because both register in `modelmigration/migrations.go`
- Within each story, the test tasks marked [P] run in parallel
- US4, US5 and US8 can be staffed in parallel once US1 to US3 are complete

---

## Parallel Example: User Story 2

```bash
# Launch the tests for User Story 2 together:
Task: "TestAppJWT in services/auth/app_jwt_test.go"
Task: "TestPermissionMapping in models/app/permission_mapping_test.go"
Task: "TestInstallationTokenNarrowing in services/app/token_test.go"
Task: "TestAppTokenSurfaceScope in tests/integration/app_token_surfaces_test.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: register an app, install it on a selection, check the install screen and coverage
5. Deploy or demo if ready

### Incremental Delivery

1. Setup and Foundational: the foundation is ready
2. US1 and US2: apps have an identity and can act (both P1). This is the core trust model
3. US3: owners can stop apps at once (P1). Do not ship US2 to users without US3
4. US4 to US7 (P2): manifests, events, user tokens and change review
5. US8 (P3): protection rules and checks

---

## Notes

### Decisions made without a reviewer

These were taken because nobody was available to answer. Each one needs a product or security owner to confirm.

- **Tests included**: the spec does not request TDD. plan.md names test files and quickstart.md defines test commands, so tests are included, kept to the fewest per story.
- **Key generation at manifest exchange (T088)**: FR-029 says confirmation generates the first key, but FR-030 and data-model.md say the private key is never stored. Generating it in the exchange transaction satisfies both the storage rule and the one-time return. The effect is that the key appears in settings only after the exchange. Owner: product and security.
- **Exchange endpoint path (T091)**: `POST /app-manifests/{code}/conversions` follows GitHub naming. contracts/manifest-flow.md does not name the path.
- **Token retention (T015)**: 30 days after expiry, chosen to match the 30-day user-token window. A-8 left the value to tasks.
- **Visibility change (T114)**: switching an app to private while it is installed on another account is refused, naming those accounts. The spec does not cover this case. Refusing is safer than silently suspending installations.
- **Owner deactivation (T080)**: sets the suspension flag only. The spec says apps stay suspended until ownership is transferred, but it gives no transfer flow, so none is built in this release.
- **Via badge persistence (T109, T110)**: data-model.md has no field that records the app on content. This task adds a nullable column to issues, comments, releases and reviews in `v372`. This is a gap in the design: API commits have no row to store the badge, so SC-007 is not fully met for commits. Owner: product.

### Constrained fields and their citing tasks

Every constrained field in data-model.md is cited by at least one implementing task:

- App: `slug` (T011, T029), `name` (T011, T032, T085), `homepage_url` (T011, T085, T117), `webhook_url` (T011, T085, T117), `callback_urls` (T011, T032, T085), `visibility` (T011, T046, T114), `webhook_secret` (T011, T032, T100), `logo_avatar_hash` (T011, T086, T117), `bot_user_id` (T011, T028), `oauth2_application_id` (T011, T042), `suspended_by_admin` (T011, T056, T079), `suspended_by_owner_state` (T011, T056, T080), `permissions` (T019, T085, T111), `events` (T020, T085, T096)
- AppKey: `fingerprint` (T012, T050, T062), `active` (T012, T050, T062), `public_key_pem` (T012, T062), `last_used_unix` (T012, T055)
- AppInstallation: `account_id` (T013, T035), `all_repositories` (T013, T030, T035), `approved_permissions` (T013, T052, T116), `approved_events` (T013, T116), `suspended` (T013, T056, T072), `installer_id` (T013, T035)
- AppInstallationRepository: `installation_id` (T014, T073), `repo_id` (T014, T030, T034)
- AppInstallationToken: `token_hash` (T015, T056, T063), `repository_ids` (T015, T052, T061), `permissions` (T015, T052, T063), `expires_unix` (T015, T052, T063), `revoked` (T015, T053, T064)
- AppManifestCode: `code_hash` (T016, T082, T087), `expires_unix` (T016, T082, T087), `used` (T016, T082, T088), `app_id` (T016, T087)
- AppCheckRun: `status` (T017, T120, T124), `conclusion` (T017, T120, T124), `name` (T017, T125)
- hook_task: `installation_id` (T009, T026, T097, T099)
- UserAuthorization: `app_id`, `user_id`, `grant_id` (T018, T108)

### Recommended MVP

User Story 1 (Phase 3), after Setup and Foundational. Note that US1 on its own is not a safe release: US2 and US3 are needed before apps can authenticate or be stopped.

### Format validation

Every task above starts with `- [ ]`, has a sequential ID (T001 to T138), uses `[P]` only for parallel-safe tasks, carries a `[USn]` label only in user story phases, and names a file path or a specific file in its description.
