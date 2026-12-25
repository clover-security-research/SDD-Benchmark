---

description: "Task list for Gitea Apps"
---

# Tasks: Gitea Apps

**Input**: Design documents from `/specs/001-gitea-apps/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: The plan (Technical Context, quickstart.md) calls for unit tests, integration tests, one migration test and one e2e test. Per `AGENTS.md`, keep them few and fast: unit tests where logic is isolated, one integration file per area, one e2e for the install flow.

**Organization**: Tasks are grouped by user story. Before touching code, read `docs/guidelines-backend.md` (Go), `docs/guidelines-frontend.md` (TS/CSS/Vue, templates), `docs/testing.md` and `docs/development.md` (config, migrations).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1…US9)
- Paths are relative to the repository root. `data-model.md` is cited as `data-model.md Entity.field` where a task implements a constrained field.

## Path Conventions

Single Gitea monolith: `models/apps`, `services/apps`, `routers/...`, `templates/...`, `web_src/js/features/apps`, `tests/integration`, `tests/e2e` (see plan.md Project Structure).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Skeleton, configuration and shared types

- [X] T001 [P] Add the `[apps]` settings section (ENABLED, ALLOW_USER_APPS, INSTALLATION_TOKEN_LIFETIME clamped to 1h, USER_TOKEN_LIFETIME, MAX_APPS_PER_OWNER, LOGO_MAX_SIZE) with load in `modules/setting/apps.go`, wire it into `modules/setting/setting.go` and document defaults in `custom/conf/app.example.ini` (FR-035, research R10)
- [X] T002 [P] Add API option/response structs (App, AppKey, Installation, InstallationToken, token request, manifest conversion result, delivery) in `modules/structs/app.go`
- [X] T003 [P] Add app webhook event types `installation` and `installation_repositories`, plus the subscribable-event list, in `modules/webhook/type.go`, and `InstallationPayload` plus the `installation` object (`id`, `account`) on payloads in `modules/structs/hook.go`
- [X] T004 [P] Add audit actions (`app:create/update/delete`, `app:key:create/delete`, `app:installation:create/delete/suspend/unsuspend`, selection change, token issue) in `models/audit/action.go` (FR-037, research R11)
- [X] T005 [P] Create the empty `models/apps` package with `main_test.go` using the standard fixture loader, and add fixture files for apps in `models/fixtures/` (`app.yml`, `app_key.yml`, `app_installation.yml`, `app_installation_repository.yml`, `app_installation_token.yml`)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, bot account, permission core and auth plumbing that every story needs

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T006 [P] Define `App` in `models/apps/app.go` per data-model.md App (`App.slug` unique and immutable, `App.name`, `App.permissions` with metadata always read, `App.events`, `App.callback_urls`, `App.webhook_secret` encrypted, `App.suspended_unix`, `App.suspended_by`, `App.suspend_reason`), with lookup by ID/slug and owner count helpers
- [X] T007 [P] Define `AppKey` in `models/apps/app_key.go` per data-model.md AppKey (`AppKey.fingerprint` unique SHA-256, `AppKey.public_key`, `AppKey.last_used_unix`), with count and lookup by fingerprint
- [X] T008 [P] Define `Installation` and `InstallationRepository` in `models/apps/installation.go` per data-model.md Installation (`Installation.repository_selection`, `Installation.permissions`, `Installation.events`, `Installation.pending_permissions`, `Installation.pending_events`, `Installation.suspended_unix`, unique `(app_id, account_id)`) and InstallationRepository (`InstallationRepository.installation_id`, `InstallationRepository.repo_id`, unique pair)
- [X] T009 [P] Define `InstallationToken` in `models/apps/installation_token.go` per data-model.md InstallationToken (`InstallationToken.token_hash` unique, `InstallationToken.token_last_eight`, `InstallationToken.permissions`, `InstallationToken.repo_ids`, `InstallationToken.expires_unix`), modeled on `models/deploykey/deploykey_token.go`, with `gia_` + 43 random alphanumerics generation, hash lookup, delete by installation and expired-row cleanup
- [X] T010 [P] Define `ManifestCode` and `InstallationRequest` in `models/apps/manifest_code.go` and `models/apps/installation_request.go` per data-model.md ManifestCode (`ManifestCode.code_hash` unique, `ManifestCode.expires_unix`) and InstallationRequest (`InstallationRequest.app_id`, `InstallationRequest.account_id`, `InstallationRequest.repo_id`, `InstallationRequest.requested_by`)
- [X] T011 Add the nullable `app_id` link on `user` in `models/user/user.go` per data-model.md "Changes to existing tables" (`user.app_id`), add `via_app_id` (default 0) on `issue`, `comment`, `release`, `review` in their models, and `app_id`/`installation_id` (INDEX) on `hook_task` in `models/webhook/hooktask.go`
- [X] T012 Create migration `modelmigration/v29/v370.go` (syncing only the new tables with `SyncWithOptions(IgnoreDropIndices...)` plus the added columns from T011), register it in the v29 migration list, and add `modelmigration/v29/v370_test.go` (research R12; depends on T006–T011)
- [X] T013 Register all `models/apps` tables in the model registry (`models/db` table list used by `models/main_test` and `modelmigration`) so fixtures and `make test-sqlite` see them (depends on T006–T010)
- [X] T014 Add bot user creation helper (`<slug>[bot]`, `UserTypeBot`, no sign-in, excluded from seat counts and user-list sign-in paths, retire-on-delete rename) in `models/user/user.go`, and `NewAppTokenUser` system doer in `models/user/user_system.go` (FR-003, research R2)
- [X] T015 Add the app permission mapping (categories none/read/write from FR-014 to unit types, metadata always read, commit-status check, org-member read) and the effective-permission branch for installation tokens (`token.permissions ∩ installation.permissions`, requires active installation, unsuspended app and covered repository) in `models/perm/access/repo_permission.go`, with a unit test in `models/perm/access/repo_permission_test.go` (research R5, R6, data-model Derived)
- [X] T016 [P] Add the `services/apps` package base: slug derivation, name/slug uniqueness check, permission/event validation helpers and the `ENABLED` gate in `services/apps/apps.go` with `services/apps/apps_test.go`
- [X] T017 [P] Add a middleware that returns 404 for all app web/API routes when `[apps] ENABLED=false` in `routers/common/` (or the existing middleware package used for feature gates) (FR-035, US9.1)

**Checkpoint**: Foundation ready – user story implementation can begin

---

## Phase 3: User Story 1 - Register an app and let it authenticate (Priority: P1) 🎯 MVP

**Goal**: Users and org owners register apps with a bot account, generate keys, and authenticate with JWTs to receive installation tokens.

**Independent Test**: Register an app, generate a key, sign a JWT, request a token for an installation of the app's own account, read a repository; the action is attributed to the bot.

### Tests for User Story 1

- [X] T018 [P] [US1] Unit tests for JWT verification (expired beyond 60 s skew, lifetime over 10 min, unknown/deleted key, key of another app than `iss`, suspended app) in `services/auth/app_jwt_test.go`
- [X] T019 [P] [US1] Integration test for register → key → JWT → installations → token → repo read as bot, JWT rejected on `/api/v1/user`, third key refused, owner limit and duplicate slug refused, in `tests/integration/apps_token_test.go`

### Implementation for User Story 1

- [X] T020 [US1] Implement app create/update/delete, owner limit and `ALLOW_USER_APPS` check, bot and linked `OAuth2Application` creation (callback URLs mirrored, `App.oauth2_application_id`), and deletion cleanup (keys, installations, tokens, authorizations, retire bot) in `services/apps/app.go` (FR-001–003, FR-005)
- [X] T021 [US1] Implement key generation (RSA 2048+, PEM returned once, only public key and `AppKey.fingerprint` stored, max 2 active, delete effective at once) in `services/apps/key.go` (FR-004)
- [X] T022 [US1] Implement JWT verification with `golang-jwt/jwt/v5` (RS256 only, `kid`, `iss`, 60 s leeway, `exp - iat ≤ 10 min`) in `services/apps/jwt.go` (FR-006, FR-007, research R3)
- [X] T023 [US1] Implement installation token issue (permissions and repositories computed from app permissions and selection, lifetime capped at 1h, narrowing by repository names and permissions, 422 when broader or empty, 403 when suspended) and revoke in `services/apps/token.go` (FR-009, FR-010, FR-013)
- [X] T024 [P] [US1] Add the JWT-only auth `Method` in `services/auth/app_jwt.go` and attach it only to the `/api/v1/app` group
- [X] T025 [P] [US1] Add the installation-token auth `Method` (prefix check, hash lookup, per-request installation/app state check, returns the bot as doer with token ID in `ExtDoerData`) in `services/auth/app_token.go`, and register it in the API/Git/LFS/package auth groups in `services/auth/group.go` and `routers/api/v1/api.go` (FR-011, research R1, R6)
- [X] T026 [US1] Add the `/api/v1/app` router (`GET /app`, `GET /app/installations`, `GET /app/installations/{id}`, `POST …/access_tokens`) in `routers/api/v1/app/app.go` and the token endpoints `GET /api/v1/installation/repositories` and `DELETE /api/v1/installation/token`, registered in `routers/api/v1/api.go` (contracts/app-api.md)
- [X] T027 [P] [US1] Add management API for own and org apps and keys (`/user/apps`, `/orgs/{org}/apps`, `…/keys`) in `routers/api/v1/user/app.go` and `routers/api/v1/org/app.go`, with swagger annotations and error codes from contracts/management-api.md
- [X] T028 [P] [US1] Add the user app settings pages (register, edit, keys with one-time PEM, client credentials, delete) in `routers/web/user/setting/apps.go`, `templates/user/settings/apps.tmpl`, `templates/user/settings/apps_edit.tmpl`, and add routes in `routers/web/web.go`
- [X] T029 [P] [US1] Add the organization app settings pages in `routers/web/org/setting/apps.go` and `templates/org/settings/apps.tmpl`, `templates/org/settings/apps_edit.tmpl`
- [X] T030 [US1] Add all UI strings for apps registration and keys to `options/locale/locale_en-US.json` (only this locale)
- [X] T031 [US1] Record audit entries for app create/update (changed fields)/delete, key create/delete and token issuance in `services/audit/app.go` and call them from T020–T023

**Checkpoint**: A registered app can authenticate and act as its bot with an installation token (installation creation arrives in US2; for this checkpoint the owner's own-account installation is created via fixtures or the US2 service)

---

## Phase 4: User Story 2 - Install an app with owner-controlled scope (Priority: P1)

**Goal**: Owners install apps with all/selected repositories; repo admins see and request apps.

**Independent Test**: Install on an org with three selected repositories; the token reaches exactly those three.

### Tests for User Story 2

- [ ] T032 [P] [US2] Integration test for selected vs all selection, selection change taking effect on existing tokens, private app install rules, and repo admin request notifying owners (not installing) in `tests/integration/apps_installation_test.go`

### Implementation for User Story 2

- [X] T033 [US2] Implement install (owner checks per FR-015, private app only on owner account, selection required), selection update, uninstall, and repository removal on repo delete/transfer-out in `services/apps/installation.go`, hooking repo delete/transfer in `services/repository/` (FR-015–FR-017)
- [X] T034 [US2] Implement installation request creation and owner notification in `services/apps/request.go` and `services/notify/` (FR-018)
- [X] T035 [P] [US2] Add management API for installations (`/orgs/{org}/installations`, `/user/installations`, PATCH selection, DELETE) in `routers/api/v1/org/app.go` and `routers/api/v1/user/app.go`, and repo endpoints in `routers/api/v1/repo/app.go` (`GET /repos/{owner}/{repo}/installations`, `POST …/installations/requests`)
- [X] T036 [P] [US2] Add the public app directory and install screen (plain-language permissions and events, repository selection, redirect to callback URL with installation ID) in `routers/web/apps/apps.go`, `templates/apps/list.tmpl`, `templates/apps/install.tmpl`, and routes in `routers/web/web.go` (FR-016, FR-019)
- [X] T037 [P] [US2] Add the repository selector Vue component in `web_src/js/features/apps/RepoSelector.vue` and mount it from `web_src/js/features/apps/index.ts`, registered in `web_src/js/index.ts`
- [X] T038 [P] [US2] Add the org installations management page in `routers/web/org/setting/apps.go` and `templates/org/settings/installations.tmpl`
- [X] T039 [P] [US2] Add the repository **Apps** settings tab (covering installations, request form) in `routers/web/repo/setting/apps.go` and `templates/repo/settings/apps.tmpl`, plus the tab link in the repo settings navbar template
- [X] T040 [US2] Add install/request UI strings to `options/locale/locale_en-US.json` and audit entries for installation create/delete and selection change in `services/audit/app.go`
- [X] T041 [US2] Add the Playwright e2e for the install flow (open app page, choose selected repositories, confirm, land on callback) in `tests/e2e/apps.test.ts`

**Checkpoint**: US1 and US2 work together: register, install, token limited to the selection

---

## Phase 5: User Story 3 - Suspend and uninstall to stop an app at once (Priority: P1)

**Goal**: Owners suspend/unsuspend/uninstall; site admins suspend an app instance-wide; effect is immediate.

**Independent Test**: Issue a token, suspend, confirm 401 on API and Git, no events; unsuspend and a new token works.

### Tests for User Story 3

- [X] T042 [P] [US3] Integration test for suspend/unsuspend/uninstall and instance-wide suspend rejecting existing tokens on API and Git-over-HTTP in `tests/integration/apps_suspend_test.go`

### Implementation for User Story 3

- [X] T043 [US3] Implement installation suspend/unsuspend (deleting outstanding tokens in the same transaction) and uninstall token deletion in `services/apps/installation.go`, and app-level suspend/unsuspend with reason in `services/apps/app.go` (FR-012, FR-034, research R9)
- [X] T044 [P] [US3] Add suspend API (`POST/DELETE …/installations/{id}/suspended`) in `routers/api/v1/org/app.go` and `routers/api/v1/user/app.go`, and admin API (`PUT/DELETE /admin/apps/{slug}/suspended`, `GET /admin/apps`) in `routers/api/v1/admin/app.go`
- [X] T045 [P] [US3] Add Suspend/Unsuspend/Uninstall buttons and show the instance-wide suspension reason on `templates/org/settings/installations.tmpl` and `routers/web/org/setting/apps.go` (US3.4)
- [X] T046 [US3] Add audit entries for suspend/unsuspend and uninstall (who and when) in `services/audit/app.go`, and UI strings in `options/locale/locale_en-US.json` (US3.5)

**Checkpoint**: All P1 stories complete – MVP

---

## Phase 6: User Story 4 - Receive one webhook stream for all installations (Priority: P2)

**Goal**: One signed delivery per active covering installation, with Recent deliveries and redelivery.

**Independent Test**: Two installations, push to each, two signed deliveries naming their installation; redeliver one.

### Tests for User Story 4

- [ ] T047 [P] [US4] Integration test for exactly-once delivery per installation, selection filtering, signature, lifecycle events while subscribed or not, nothing while suspended except `suspended`, inactive webhook, redelivery in `tests/integration/apps_webhook_test.go`

### Implementation for User Story 4

- [X] T048 [US4] Implement app fan-out (active, unsuspended installations covering the repo, subscribed app with active URL, one `HookTask` with `app_id`/`installation_id`, `installation` object in payload, lifecycle events bypassing subscription) in `services/webhook/app.go`, and call it from `PrepareWebhooks` in `services/webhook/webhook.go` (FR-024–FR-026, research R7)
- [X] T049 [US4] Make delivery resolve target URL and secret from the app at send time and sign with HMAC-SHA256 `X-Gitea-Signature` in `services/webhook/deliver.go`
- [X] T050 [US4] Emit lifecycle events from install, suspend, unsuspend, uninstall and selection change in `services/apps/installation.go` via `services/webhook/app.go`
- [X] T051 [P] [US4] Add app deliveries list and redelivery (API `GET …/apps/{slug}/deliveries`, `POST …/deliveries/{id}/redeliver` in `routers/api/v1/user/app.go` and `routers/api/v1/org/app.go`; UI Recent deliveries in `routers/web/user/setting/apps.go` and `templates/user/settings/apps_deliveries.tmpl`, with the same for orgs) and show inactive-webhook state in app settings (FR-027, US4.5)

**Checkpoint**: Event-driven apps work

---

## Phase 7: User Story 5 - Create an app from a manifest in one step (Priority: P2)

**Goal**: Manifest post → confirmation page → create app and first key → single-use code exchange.

**Independent Test**: Post, confirm, exchange once successfully and a second time unsuccessfully.

### Tests for User Story 5

- [ ] T052 [P] [US5] Unit tests for manifest validation and logo fetch limits (non-image, oversize, slow server, 6 redirects, redirect to disallowed host, decode failure, excerpt only for permitted hosts) in `services/apps/manifest_test.go` and `services/apps/logo_test.go`
- [X] T053 [P] [US5] Integration test for confirm creates nothing before confirmation, code exchange once and expiry, and invalid manifest creating nothing, in `tests/integration/apps_manifest_test.go`

### Implementation for User Story 5

- [X] T054 [US5] Implement logo fetch with `egress.NewSecurityPolicy("app-logo")` client (10 s timeout, 5-redirect `CheckRedirect`, size cap from `[apps] LOGO_MAX_SIZE`, resize to 256×256, store in `storage.Avatars`, diagnostics of status/content type/first 2 KB as plain text only for permitted hosts) in `services/apps/logo.go`, and reuse it for later logo URL changes in `services/apps/app.go` (FR-030, FR-031, US5.6)
- [X] T055 [US5] Implement manifest parsing/validation (required `name`, `url`, `redirect_url`; per-field problems with received value) and conversion (create app and first key, `ManifestCode` stored hashed, 10 minutes, one-time payload encrypted, deleted on exchange) in `services/apps/manifest.go` (FR-028, FR-029)
- [X] T056 [P] [US5] Add manifest web handlers (`POST /apps/new/manifest`, `POST /apps/new/manifest/confirm` with CSRF, org variant, sign-in prompt returning to confirmation) in `routers/web/apps/manifest.go` and `routers/web/org/setting/apps.go`, and template `templates/apps/manifest_confirm.tmpl` naming the owner account and showing the stored logo
- [X] T057 [P] [US5] Add the code-exchange endpoint `POST /api/v1/app/manifests/{code}/conversions` (no JWT, 404 on reuse/expiry) in `routers/api/v1/app/manifest.go`
- [X] T058 [US5] Add manifest UI strings to `options/locale/locale_en-US.json`

**Checkpoint**: Manifest registration works end to end

---

## Phase 8: User Story 6 - Act on behalf of a signed-in user (Priority: P2)

**Goal**: User-to-server tokens via the OAuth2 flow, with intersection of rights and "via app" badge.

**Independent Test**: Authorize, create a release in an installed repository, check author and badge; no access outside the app's installations or the user's rights.

### Tests for User Story 6

- [ ] T059 [P] [US6] Unit test for the user-token permission intersection (lesser of installation and user rights, not covered, user lost access, suspended) in `models/perm/access/repo_permission_test.go`
- [X] T060 [P] [US6] Integration test for authorization-code flow lifetimes (8 h / 30 d), refresh, revoke, release authorship and `via_app_id`, denial on uncovered/unreadable repositories in `tests/integration/apps_user_token_test.go`

### Implementation for User Story 6

- [X] T061 [US6] Apply app-linked client lifetimes (`USER_TOKEN_LIFETIME`, 30 d refresh) only for clients linked from `App.oauth2_application_id` in `services/oauth2_provider/`, leaving other OAuth2 apps unchanged (FR-021, FR-038)
- [X] T062 [US6] Resolve the app from the OAuth2 token's client in `services/auth/oauth2.go` and store it in request context, and add the user-token permission branch (`installation ∩ user`, per request, covered repos only) in `models/perm/access/repo_permission.go` (FR-022, research R4)
- [X] T063 [US6] Record `via_app_id` when creating issues, comments, releases, reviews and API commits with a user token in `services/issue/`, `services/release/`, `services/pull/` and `routers/api/v1/repo/` call sites (FR-023)
- [X] T064 [P] [US6] Render the "via <app>" badge on issues, comments, releases and reviews in `templates/repo/issue/view_content/`, `templates/repo/release/list.tmpl` and shared avatar/author templates, and add locale string in `options/locale/locale_en-US.json`

**Checkpoint**: Apps can act for users with bounded rights

---

## Phase 9: User Story 7 - Keep owners in control when an app changes (Priority: P2)

**Goal**: Notify installation owners on permission/event changes; reductions immediate, increases pending approval.

**Independent Test**: Add a permission to an installed app: owners notified, line marked Updated/pending, new tokens lack it until approved.

### Tests for User Story 7

- [ ] T065 [P] [US7] Unit test for permission/event diff into granted reductions and pending increases, and public→private rules in `services/apps/app_test.go`
- [X] T066 [P] [US7] Integration test for notification, pending state, approval, and token content before/after in `tests/integration/apps_changes_test.go`

### Implementation for User Story 7

- [X] T067 [US7] Implement diff on app update: apply reductions to `Installation.permissions`/`Installation.events` at once, put increases into `Installation.pending_permissions`/`Installation.pending_events`, and enforce public→private install rules in `services/apps/app.go` and `services/apps/installation.go` (FR-020, US7.4)
- [X] T068 [US7] Implement owner approval of pending changes in `services/apps/installation.go` and in the PATCH handler of `routers/api/v1/org/app.go` and `routers/api/v1/user/app.go`
- [X] T069 [US7] Send in-app and email notifications listing exactly what changed in `services/notify/` and `services/mailer/` with template `templates/mail/app_changed.tmpl`
- [X] T070 [P] [US7] Show **Updated** markers and approve action on `templates/org/settings/installations.tmpl` and the user installations page, and add strings to `options/locale/locale_en-US.json`

**Checkpoint**: App owners cannot silently widen access

---

## Phase 10: User Story 8 - Let bots do release and merge work and post statuses (Priority: P3)

**Goal**: Bots selectable in branch protection allowlists; commit status write permission.

**Independent Test**: Add bot to merge allowlist, merge with its token, post a status that satisfies a required check.

### Tests for User Story 8

- [ ] T071 [P] [US8] Integration test for allowlist selection, inactive entry on suspension/non-coverage, and status post with and without permission in `tests/integration/apps_branch_protection_test.go`

### Implementation for User Story 8

- [X] T072 [US8] Include bots of apps installed on the owner and covering the repository in the allowlist candidate search in `routers/web/repo/setting/protected_branch.go` and `routers/api/v1/repo/branch.go`, and treat entries as inactive in `models/git/protected_branch.go` permission checks when installation is suspended/uninstalled/not covering (FR-032)
- [X] T073 [US8] Enforce commit statuses permission for installation tokens in `routers/api/v1/repo/status.go` and show inactive allowlist entries in `templates/repo/settings/protected_branch.tmpl` (FR-033)

**Checkpoint**: Release and merge bots work on protected branches

---

## Phase 11: User Story 9 - Administer apps on the instance (Priority: P3)

**Goal**: Configurable and visible app administration.

**Independent Test**: Disable user apps: normal user cannot register, org owner can; suspend from admin page stops tokens.

### Tests for User Story 9

- [X] T074 [P] [US9] Integration test for apps disabled (404 on routes, tokens/JWT rejected, data retained), `ALLOW_USER_APPS=false`, and token lifetime clamp to 1h in `tests/integration/apps_admin_test.go`

### Implementation for User Story 9

- [X] T075 [P] [US9] Add Site administration → Apps page (apps, owners, visibility, install counts, suspension status, suspend/unsuspend with reason) in `routers/web/admin/apps.go`, `templates/admin/apps.tmpl`, the admin navbar entry and routes in `routers/web/web.go`
- [X] T076 [US9] Enforce `ENABLED`, `ALLOW_USER_APPS` and lifetime clamp in `services/apps/app.go` and `services/apps/token.go`, and ensure auth methods in `services/auth/app_jwt.go` and `services/auth/app_token.go` reject when disabled
- [X] T077 [US9] Add admin UI strings to `options/locale/locale_en-US.json`

**Checkpoint**: All stories functional

---

## Phase 12: Polish & Cross-Cutting Concerns

- [X] T078 [P] Add cron task removing expired `InstallationToken` and `ManifestCode` rows in `services/cron/tasks_basic.go` and its locale strings
- [X] T079 [P] Delete apps with their owning user or organization and handle repo rename/transfer/delete in `services/user/delete.go`, `services/org/` and `services/repository/` (Edge Cases)
- [X] T080 [P] (skipped: `docs/` holds only contributor docs) Add user docs for apps (registration, keys, installation, manifest, config) in `docs/` following the docs conventions in `AGENTS.md`, if a user-facing docs location exists in the repo; otherwise skip
- [X] T081 Regression check that OAuth2 applications, PATs and machine users are unchanged: run `TestAPIOAuth2*` and token integration tests (FR-038, SC-012)
- [X] T082 Run `make fmt`, `make lint-go`, `make lint-js`, `make lint-templates`, `make lint-css`, `make generate-swagger`, `make tidy` as applicable, and fix issues
- [ ] T083 Run the quickstart.md automated commands and manual scenarios and fix failures

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** blocks all stories → **Stories 3–11** → **Polish (12)**
- Within Foundational: T006–T010 parallel, then T011, then T012–T013; T014, T015 after T011; T016, T017 parallel

### User Story Dependencies

- **US1 (P1)**: after Foundational
- **US2 (P1)**: after Foundational; its end-to-end token check uses US1 token issue (T023, T025)
- **US3 (P1)**: after US2 service (T033), as it extends the installation service
- **US4 (P2)**: after US2 (installations) and T003
- **US5 (P2)**: after US1 (app and key services)
- **US6 (P2)**: after US1 and US2
- **US7 (P2)**: after US2
- **US8 (P3)**: after US1 and US2
- **US9 (P3)**: after US1; T076 touches files from US1

### Within Each Story

- Tests first where listed, expected to fail before implementation
- Models → services → auth/routers → templates → locale
- Tasks touching the same file (`services/apps/installation.go`, `services/apps/app.go`, `options/locale/locale_en-US.json`, `routers/web/web.go`) are sequential

## Parallel Example: User Story 1

```text
Task: T018 JWT unit tests in services/auth/app_jwt_test.go
Task: T019 token integration test in tests/integration/apps_token_test.go
Task: T024 JWT auth Method in services/auth/app_jwt.go
Task: T025 token auth Method in services/auth/app_token.go
Task: T027 management API in routers/api/v1/user/app.go and routers/api/v1/org/app.go
Task: T028 user settings pages in routers/web/user/setting/apps.go
```

## Implementation Strategy

### MVP First (P1 stories)

1. Phase 1 Setup, then Phase 2 Foundational
2. US1 → validate with the independent test
3. US2 → validate selection scoping
4. US3 → validate instant suspension
5. Stop and validate: this is the MVP, since it delivers identity, owner control and containment

### Incremental Delivery

Add US4 (events), US5 (manifest), US6 (user tokens), US7 (change control), then US8 and US9, validating each independently and running the regression check (T081) after US6.

## Notes

- [P] tasks touch different files and have no incomplete dependencies
- Commit after each task or logical group, using Conventional Commits
- Only `locale_en-US.json` is edited for locale strings
