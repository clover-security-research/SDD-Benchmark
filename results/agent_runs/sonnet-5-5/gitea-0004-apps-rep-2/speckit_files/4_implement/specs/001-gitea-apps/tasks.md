---

description: "Task list for Gitea Apps"
---

# Tasks: Gitea Apps

**Input**: Design documents from `/specs/001-gitea-apps/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: The spec does not request TDD, but plan.md and `AGENTS.md` require the fewest, fastest tests. Each story therefore has a small number of test tasks: unit tests for pure logic, a few integration tests (`tests/integration/app_*_test.go`), one e2e test for the install screen. Write them before the implementation they cover and confirm they fail first.

**Organization**: Tasks are grouped by user story so each can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1–US9)
- Field constraints are cited as `data-model.md` `Entity.field`; the canonical rule lives there and is not repeated here.

## Path Conventions

Gitea layered layout (plan.md): `models/app`, `services/app`, `services/auth`, `routers/api/v1/...`, `routers/web/...`, `templates/`, `web_src/js/`, `modelmigration/v1_27/`. Import aliases are `app_model` and `app_service`. Run `make fmt` after Go edits and the matching `make lint-*` before finishing a phase. New `.go` files carry the 2026 copyright header. Only `options/locale/locale_en-US.json` is edited for strings.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration and scaffolding shared by every story

- [X] T001 Read `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/testing.md` and `docs/development.md` (migrations) and check GitHub/GitLab app prior art noted in contracts/app-api.md; no file changes
- [X] T002 [P] Add `[apps]` settings (`ENABLED`, `ALLOW_USER_REGISTRATION`, `INSTALLATION_TOKEN_LIFETIME` clamped to 1h with a startup warning, `USER_TOKEN_LIFETIME`, `MAX_APPS_PER_OWNER`, `LOGO_MAX_SIZE`) in `modules/setting/apps.go` and load it from `modules/setting/setting.go`
- [X] T003 [P] Document the `[apps]` section in `custom/conf/app.example.ini`
- [X] T004 [P] Create empty package scaffolding with doc comments: `models/app/`, `services/app/`, `routers/api/v1/app/`, `routers/web/app/`, `templates/app/`
- [X] T005 [P] Add API request/response structs `App`, `Installation`, `InstallationToken`, create/edit options, `AppKey`, `AppDelivery` in `modules/structs/app.go`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, catalogs, bot identity and gating that every story needs

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T006 [P] Create `App` model (table `app`) with validation per `data-model.md` `app.slug`, `app.callback_urls`, `app.permissions`, `app.events` and `app.owner_id` limit, registered with `db.RegisterModel`, in `models/app/app.go`
- [X] T007 [P] Create `AppKey` model (table `app_key`) honoring `data-model.md` `app_key.public_key_pem` and `app_key.fingerprint` and the two-key rule, in `models/app/key.go`
- [X] T008 [P] Create `Installation` and `InstallationRepo` models honoring `data-model.md` `app_installation.repository_selection`, `app_installation.permissions`, `app_installation.events` and `app_installation_repo` uniqueness, in `models/app/installation.go`
- [X] T009 [P] Create `InstallationToken` model honoring `data-model.md` `app_installation_token.expires_unix`, `app_installation_token.repo_ids` and `app_installation_token.token_hash`, in `models/app/token.go`
- [X] T010 [P] Create `ManifestCode` model honoring `data-model.md` `app_manifest_code.expires_unix` and `app_manifest_code.code_hash`, in `models/app/manifest_code.go`
- [X] T011 [P] Create `Delivery` model (table `app_delivery`) per `data-model.md` `app_delivery.uuid` and related fields, in `models/app/delivery.go`
- [X] T012 [P] Add catalogs (permission categories with none/read/write, supported events, lifecycle events, event→category map from contracts/events.md) and the approved∩requested / widening diff logic in `models/app/catalog.go`
- [X] T013 [P] Unit tests for catalog validation, `metadata` always read, `members` read-only, intersection and widening diff in `models/app/catalog_test.go`
- [X] T014 Add `oauth2_application.app_id` in `models/auth/oauth2.go` and `via_app_id` on issue, comment, review, release per `data-model.md` "Added columns" in `models/issues/issue.go`, `models/issues/comment.go`, `models/issues/review.go`, `models/repo/release.go`; hide app-linked rows from the user's OAuth2 list
- [X] T015 Write the migration creating all tables and added columns in `modelmigration/v1_27/` (next free version file, register in the migrations list) with a test in the same folder (depends on T006–T011, T014)
- [X] T016 [P] Add audit actions for app, key, installation, selection, suspension and token issue via `define(...)` in `models/audit/action.go` and recording helpers in `services/audit/`
- [X] T017 [P] Add `ExtDoerData` kinds for app-installation and app-user in `models/user/user_extdata.go`
- [X] T018 Create the bot user (`UserTypeBot`, `ProhibitLogin`, random unusable password, excluded from regular-user counts and `IsIndividual`) helper in `services/app/bot.go`, after auditing existing `UserTypeBot` usages (research R1)
- [X] T019 [P] Add an "apps enabled" web and API middleware returning 404 in `routers/common/` and wire it in `routers/api/v1/api.go` and `routers/web/web.go` as routes are added
- [X] T020 [P] Add the `installation` and `installation_repositories` webhook event types in `modules/webhook/`

**Checkpoint**: Foundation ready - user story implementation can begin

---

## Phase 3: User Story 1 - Install an app with owner-reviewed access (Priority: P1) 🎯 MVP

**Goal**: Register apps with a bot identity and let owners install them on chosen repositories.

**Independent Test**: Register an app under a user, install it as an org owner on two selected repositories, verify installation record, bot account and reviewed permission list; private-app and non-owner refusals.

### Tests for User Story 1

- [X] T021 [P] [US1] Unit tests for registration limits and slug rules in `services/app/app_test.go`
- [ ] T022 [P] [US1] Integration test: register, install (selected repos, callback redirect with `installation_id`), private-app refusal, non-owner refusal, permission-hash mismatch refresh in `tests/integration/app_install_test.go`
- [ ] T023 [P] [US1] E2E test for the install screen in `tests/e2e/app-install.test.ts`

### Implementation for User Story 1

- [X] T024 [US1] Implement create/update/delete app (bot user, linked OAuth2 application with client secret shown once, per-owner limit from `data-model.md` `app.owner_id`, `[bot]` slug validity per `data-model.md` `app.slug`) in `services/app/app.go`
- [X] T025 [US1] Implement install service (owner check, visibility rule for private apps, `data-model.md` `app_installation.repository_selection` handling, displayed-permissions hash check from research R11, installer recorded in `app_installation.installer_id`) in `services/app/installation.go`
- [X] T026 [US1] Implement app deletion and account deletion cleanup (bot, keys, tokens, installations, authorizations, notifications to installation owners) in `services/app/app.go` and the user/org delete path in `services/user/delete.go`
- [X] T027 [P] [US1] Repository delete/transfer cleanup of `app_installation_repo` rows in `services/repository/` delete and transfer functions
- [X] T028 [P] [US1] App settings pages (list, create, edit, delete, show App ID and client credentials) for users and orgs in `routers/web/app/settings.go`, `templates/user/settings/apps.tmpl`, `templates/org/settings/apps.tmpl`
- [X] T029 [US1] App directory and app page in `routers/web/app/directory.go`, `templates/app/directory.tmpl`, `templates/app/view.tmpl` (no install counts)
- [X] T030 [US1] Install screen with plain-language permission/event list, account picker, all/selected repository choice, confirm and redirect in `routers/web/app/install.go`, `templates/app/install.tmpl`, `web_src/js/features/app-install.ts`
- [X] T031 [P] [US1] Account owners' installations list and repository-selection editing in `routers/web/app/installations.go`, `templates/user/settings/installations.tmpl`, `templates/org/settings/installations.tmpl`
- [X] T032 [P] [US1] Repository Apps settings (covering installations, request an app notifying owners) in `routers/web/repo/setting/apps.go`, `templates/repo/settings/apps.tmpl`
- [X] T033 [P] [US1] Management API for apps and installations (`/user/apps`, `/orgs/{org}/apps`, `/apps/{slug}`, `POST /apps/{slug}/installations`, selection add/remove, `/repos/{owner}/{repo}/installations`, `app_requests`, user/org installation lists) with swagger comments in `routers/api/v1/user/app.go`, `routers/api/v1/org/app.go`, `routers/api/v1/repo/app.go`, `routers/api/v1/app/management.go` and structs registered in `routers/api/v1/swagger/app.go`
- [X] T034 [US1] Record audit entries for app create/update/delete, install, selection change in `services/app/` using T016 helpers
- [X] T035 [US1] Add UI strings to `options/locale/locale_en-US.json`; run `make generate-swagger`, `make lint-go lint-templates lint-js`

**Checkpoint**: US1 is fully functional and testable on its own

---

## Phase 4: User Story 2 - The app authenticates and acts as its bot (Priority: P1)

**Goal**: JWT-authenticated apps obtain one-hour installation tokens and work as the bot within the installation's reach.

**Independent Test**: Generate a key, sign a JWT, list installations, obtain a token, create an issue in a covered repository (author is the bot), fail on an uncovered repository.

### Tests for User Story 2

- [X] T036 [P] [US2] Unit tests for JWT verification (wrong alg, other app's key, deleted key, over-long, `iat` skew 60 s) in `services/auth/app_test.go`
- [ ] T037 [P] [US2] Unit tests for token request narrowing and effective permission computation in `services/app/token_test.go`
- [ ] T038 [P] [US2] Integration test for the JWT → token → API/Git/LFS/package flow, outside-selection and outside-category denial, token self-revocation, key deletion in `tests/integration/app_token_test.go`

### Implementation for User Story 2

- [X] T039 [US2] Implement key generation (private PEM returned once, only `data-model.md` `app_key.public_key_pem` and `app_key.fingerprint` stored, max two keys, immediate delete, `last_used_unix` update) in `services/app/key.go`
- [X] T040 [US2] Implement the `AppJWT` auth method (RS256 only, keys selected by the `iss` app, `exp − iat ≤ 600 s`, 60 s skew, suspended/disabled app rejected) in `services/auth/app.go`
- [X] T041 [US2] Implement token issue (computed permissions/repos, narrowing within selection, 422 on widening, `data-model.md` `app_installation_token.expires_unix` capped by setting, hash/salt/last-eight storage like `access_token`, refusal for suspended installation/app) and revoke in `services/app/token.go`
- [X] T042 [US2] Implement the `AppInstallationToken` auth method (`gia_` prefix check, per-request reload of token, installation and app, sets app-installation `ExtDoerData`) in `services/auth/app.go`
- [X] T043 [US2] Register both methods first in the API, Git, LFS and package auth groups in `services/auth/` group setup and `routers/api/v1/api.go`, `routers/web/web.go`, `routers/private/` as applicable
- [X] T044 [US2] Add the app-doer dispatch to `GetDoerRepoPermission` (categories → units, intersect token repo list with live installation coverage) in `models/perm/access/repo_permission.go`
- [X] T045 [US2] Map categories to `AccessTokenScope`s and deny user, admin, notification, tokens, apps and repository-deletion routes for app doers in `models/user/user_extdata.go` and `services/auth/`; verify a `contents: read` token cannot reach issue or release routes (research R4)
- [X] T046 [P] [US2] App-level endpoints `GET /app`, `GET /app/installations`, `GET /app/installations/{id}`, `POST /app/installations/{id}/access_tokens` in `routers/api/v1/app/app.go`
- [X] T047 [P] [US2] Installation-token endpoints `GET /installation/repositories` and `DELETE /installation/token` in `routers/api/v1/app/installation.go`
- [X] T048 [P] [US2] Key management API (`/apps/{slug}/keys`) and key UI with one-time PEM download in `routers/api/v1/app/key.go`, `routers/web/app/keys.go`, `templates/app/keys.tmpl`
- [X] T049 [P] [US2] Cron task purging expired installation tokens in `services/cron/tasks_basic.go` and `services/app/token.go`
- [X] T050 [US2] Audit key create/delete and token issue (installation, repo count, permissions, no token value) in `services/app/key.go` and `services/app/token.go`
- [X] T051 [US2] Add locale strings; run `make generate-swagger`, `make lint-go`

**Checkpoint**: US1 and US2 work independently; apps can authenticate and act

---

## Phase 5: User Story 3 - Suspend or uninstall to cut off access at once (Priority: P1)

**Goal**: Owners and site admins can immediately cut off an installation or app.

**Independent Test**: Issue a token, suspend, verify the token is refused at once and events stop; unsuspend and a new token works.

### Tests for User Story 3

- [ ] T052 [P] [US3] Integration test: suspend/unsuspend/uninstall with pre-issued tokens refused on next request, non-owner refusal, app-level instance suspension in `tests/integration/app_suspend_test.go`

### Implementation for User Story 3

- [X] T053 [US3] Implement suspend, unsuspend and uninstall (`data-model.md` `app_installation.suspended_unix` and `suspended_by_id`, owners only) and app-level suspension (`data-model.md` `app.suspended_unix`) in `services/app/installation.go` and `services/app/app.go`
- [X] T054 [US3] Ensure the auth methods from T040/T042 reject suspended installation/app, deleted installation and deleted app on every request in `services/auth/app.go` (verify with T052)
- [X] T055 [P] [US3] Suspend/unsuspend/uninstall controls on the installation page in `routers/web/app/installations.go`, `templates/user/settings/installations.tmpl`, `templates/org/settings/installations.tmpl`
- [X] T056 [P] [US3] API endpoints `PUT/DELETE .../installations/{id}/suspended`, `DELETE .../installations/{id}` for user and org in `routers/api/v1/user/app.go`, `routers/api/v1/org/app.go`
- [X] T057 [P] [US3] Audit suspension, unsuspension and uninstall in `services/app/installation.go`
- [X] T058 [US3] Locale strings and lint (`make lint-go lint-templates`)

**Checkpoint**: Incident containment works

---

## Phase 6: User Story 4 - Create an app from a manifest (Priority: P2)

**Goal**: One-step app creation from an external manifest with safe logo fetching.

**Independent Test**: Post a manifest, confirm, exchange the code once; second and expired exchanges fail; bad logo shows field errors.

### Tests for User Story 4

- [ ] T059 [P] [US4] Unit tests for manifest validation and logo fetch (redirect limit, timeout, size limit, non-image, blocked host without excerpt, 2 KB escaped excerpt) in `services/app/manifest_test.go`
- [ ] T060 [P] [US4] Integration test for confirm → redirect with code → single exchange → second exchange 404 → expired code 404 in `tests/integration/app_manifest_test.go`

### Implementation for User Story 4

- [X] T061 [US4] Implement manifest parsing and per-field validation (unknown permission/event, non-http(s) URLs) in `services/app/manifest.go`
- [X] T062 [US4] Implement logo fetch with `egress.NewWebhookPolicy`, ≤5 redirects, 10 s timeout, `[apps] LOGO_MAX_SIZE`, resize to 256×256 into avatar storage in `services/app/logo.go`; reuse it for logo URL changes in `services/app/app.go`
- [X] T063 [US4] Implement confirmation creation from the server-stored validated manifest, first key generation, and code issue (`data-model.md` `app_manifest_code.expires_unix`, `app_manifest_code.code_hash`, `app_manifest_code.secret_payload_encrypted` via `modules/secret`) in `services/app/manifest.go`
- [X] T064 [US4] Implement single-use conversion that clears the payload and cron cleanup of expired payloads in `services/app/manifest.go` and `services/cron/tasks_basic.go`
- [ ] T065 [P] [US4] Web handlers and template for manifest receipt (sign-in return with manifest kept in session, CSRF exemption for the render-only page), confirmation with per-field errors, and confirm POST in `routers/web/app/manifest.go`, `templates/app/manifest_confirm.tmpl`
- [X] T066 [P] [US4] `POST /api/v1/app-manifests/{code}/conversions` (unauthenticated) in `routers/api/v1/app/manifest.go`
- [X] T067 [US4] Audit app creation via manifest; locale strings; lint

**Checkpoint**: Manifest creation works independently

---

## Phase 7: User Story 5 - Act on behalf of a signed-in user (Priority: P2)

**Goal**: User-to-server tokens capped by the user's own rights and installation coverage.

**Independent Test**: Authorize as a user with read on repo A and write on repo B (both covered, release write): release creation succeeds only on B and shows the badge.

### Tests for User Story 5

- [ ] T068 [P] [US5] Unit tests for the min(user, installation) permission computation in `models/perm/access/repo_permission_app_test.go`
- [ ] T069 [P] [US5] Integration test: authorize, read-only denial, uncovered repo denial, loss of access and suspension take effect at once, revocation, "via" badge in `tests/integration/app_user_token_test.go`

### Implementation for User Story 5

- [X] T070 [US5] Detect app-linked OAuth2 applications during token resolution and yield user plus app-user `ExtDoerData`, with app token lifetimes (`USER_TOKEN_LIFETIME`, refresh 30 days) in `services/auth/oauth2.go` and `services/oauth2_provider/`
- [X] T071 [US5] Extend `GetDoerRepoPermission` for app-user: repos covered by an active installation and visible to the user, permission = lesser of user and installation, evaluated per request, in `models/perm/access/repo_permission.go`
- [X] T072 [US5] Set `via_app_id` from the doer only (never request input) in issue, comment, review and release creation services in `services/issue/`, `services/release/`, `services/pull/`
- [ ] T073 [P] [US5] Show the "via <app>" badge in issue, comment, review, release and activity templates in `templates/repo/issue/view_content/`, `templates/repo/release/`, `templates/user/dashboard/feeds.tmpl`
- [ ] T074 [P] [US5] "Act on your behalf" wording for app-linked clients on the authorize page in `templates/user/auth/grant.tmpl` and `routers/web/auth/oauth2_provider.go`
- [X] T075 [US5] Locale strings; lint

**Checkpoint**: Delegated access works without exceeding the user's rights

---

## Phase 8: User Story 6 - Receive one event stream for all installations (Priority: P2)

**Goal**: Signed deliveries to apps for covered, permitted events, with redelivery.

**Independent Test**: Install on two accounts, push to a covered and an uncovered repository, verify exactly one signed delivery; redeliver.

### Tests for User Story 6

- [X] T076 [P] [US6] Unit tests for the delivery rule (coverage, suspension, approved ∩ requested, category read) and HMAC signature in `services/app/delivery_test.go`
- [ ] T077 [P] [US6] Integration test: push to covered/uncovered repository, delivery list, redeliver, refusal when suspended, forbidden-host failure visible in `tests/integration/app_event_test.go`

### Implementation for User Story 6

- [X] T078 [US6] Implement `PrepareDeliveries` (one indexed query, skipped when no installation exists) and payload `installation` object in `services/app/delivery.go`
- [X] T079 [US6] Hook `PrepareDeliveries` into `PrepareWebhooks` in `services/webhook/webhook.go`
- [X] T080 [US6] Implement delivery with `X-Gitea-Signature` HMAC-SHA256 (secret decrypted from `data-model.md` `app.webhook_secret_encrypted`), existing egress policy and retries, recording `app_delivery` rows in `services/app/delivery.go` and the delivery queue in `services/webhook/deliver.go`
- [X] T081 [US6] Implement lifecycle notices (`installation` created/deleted/suspend/unsuspend, `installation_repositories` added/removed) sent regardless of subscriptions when the webhook is active, called from `services/app/installation.go`
- [ ] T082 [P] [US6] Recent deliveries list and redeliver in web and API (`/apps/{slug}/deliveries`, redeliver 204/422) in `routers/web/app/deliveries.go`, `templates/app/deliveries.tmpl`, `routers/api/v1/app/delivery.go`
- [X] T083 [US6] Locale strings; lint; `make generate-swagger`

**Checkpoint**: Event stream works independently

---

## Phase 9: User Story 7 - Evolve an app with owner consent (Priority: P3)

**Goal**: Widening requires owner approval; narrowing applies at once; owners are notified.

**Independent Test**: Add a permission to an installed app; installation owner is notified, line marked **Updated**, tokens lack it until approved.

### Tests for User Story 7

- [ ] T084 [P] [US7] Integration test for widening, narrowing, event addition, public→private and approval in `tests/integration/app_update_test.go`

### Implementation for User Story 7

- [X] T085 [US7] On app update compute the diff, notify owners of every installation in-app and by email (`services/notify`, `services/mailer`, `templates/mail/app_updated.tmpl`) in `services/app/app.go` and `services/app/notify.go`
- [X] T086 [US7] Implement approval copying requested into approved (`data-model.md` `app_installation.permissions` and `app_installation.events`) and the **Updated** flag in `services/app/installation.go`
- [X] T087 [P] [US7] **Updated** markers and Approve action in `routers/web/app/installations.go` and installation templates; approve API `POST .../installations/{id}/approve` in `routers/api/v1/user/app.go`, `routers/api/v1/org/app.go`
- [ ] T088 [US7] Enforce visibility change rules (existing installations keep working, new ones elsewhere refused) in `services/app/installation.go`
- [X] T089 [US7] Audit changed fields; locale strings; lint

**Checkpoint**: Consent model holds over time

---

## Phase 10: User Story 8 - Allow bots to merge and push on protected branches (Priority: P3)

**Goal**: Bots of installed apps are selectable in branch-protection allowlists; statuses can be required checks.

**Independent Test**: Allowlist a bot for merging, merge with its token, and block merge via a required status it posts.

### Tests for User Story 8

- [ ] T090 [P] [US8] Integration test: bot search visibility, allowlisted merge capped by token permissions, status write allowed/denied, required status blocks merge in `tests/integration/app_protection_test.go`

### Implementation for User Story 8

- [ ] T091 [US8] Extend protected-branch user search to include bots of apps installed on the repository owner (and exclude others) in `routers/web/repo/setting/protected_branch.go` and `models/user/search.go`
- [X] T092 [US8] Enforce `commit_statuses` write for app doers on status creation in `routers/api/v1/repo/status.go` and `models/perm/access/repo_permission.go`
- [ ] T093 [US8] Verify suspended installations make allowlist entries grant nothing (covered by token rejection) and fix gaps in `models/git/protected_branch.go` callers if any

**Checkpoint**: Release and merge bots work on protected branches

---

## Phase 11: User Story 9 - Administer and observe apps (Priority: P3)

**Goal**: Admin settings, Site administration page and audit coverage.

**Independent Test**: Toggle each setting and verify behavior; each lifecycle action yields an audit entry without secrets.

### Tests for User Story 9

- [ ] T094 [P] [US9] Integration test: apps disabled (404/401, data kept), user registration disabled, per-owner limit, token lifetime clamp, admin app list and suspend in `tests/integration/app_admin_test.go`
- [X] T095 [P] [US9] Unit test that audit metadata never contains private keys, secrets or token values in `services/app/audit_test.go`

### Implementation for User Story 9

- [X] T096 [US9] Enforce `ENABLED`, `ALLOW_USER_REGISTRATION` (org owners exempt) and `MAX_APPS_PER_OWNER` with clear messages in `services/app/app.go` and the middleware from T019
- [X] T097 [P] [US9] Site administration → Apps page (owner, visibility, installation count, suspension state, suspend/unsuspend) in `routers/web/admin/apps.go`, `templates/admin/apps.tmpl`, admin navbar in `templates/admin/navbar.tmpl`
- [X] T098 [P] [US9] Admin API `GET /admin/apps`, `PUT/DELETE /admin/apps/{slug}/suspended` in `routers/api/v1/admin/app.go`
- [ ] T099 [US9] Review that every FR-039 action is audited with changed fields only across `services/app/`; fill gaps
- [X] T100 [US9] Locale strings; `make generate-swagger`; lint

**Checkpoint**: All user stories complete

---

## Phase 12: Polish & Cross-Cutting Concerns

- [ ] T101 [P] Add user-facing docs for apps only if a docs folder for features exists in this repository; otherwise note the docs-repo follow-up in the PR description
- [X] T102 Run `make fmt`, `make tidy` (if `go.mod` changed), `make lint-go`, `make lint-js`, `make lint-css`, `make lint-templates`, `make generate-swagger`, `make swagger-validate`
- [ ] T103 Run `make test-backend` to confirm existing OAuth2, access token and webhook tests are unchanged (SC-009)
- [ ] T104 Run the quickstart.md manual end-to-end scenarios and the automated block, fix discrepancies
- [ ] T105 Security pass: confirm no secret/token is logged or stored recoverably, tokens cannot issue tokens, and every outbound request obeys the egress policy
- [ ] T106 Capture before/after dark-theme screenshots of the changed UI for the PR per `AGENTS.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** blocks all stories.
- **US1 (3)** is the MVP base; **US2** needs US1's app and installation services.
- **US3** needs US2's auth methods (T040/T042). **US6** needs US1 installation services and US3's suspension state.
- **US4** needs US1's app creation and US2 key generation. **US5** needs US1 and the OAuth2 link from T014/T024. **US7** needs US1. **US8** needs US2. **US9** needs US1; T096 refines gating added earlier.
- **Polish (12)** after the desired stories.

### Within Each Story

Tests first (failing), then models/services, then handlers/templates, then audit/locale/lint.

### Parallel Opportunities

- Phase 1: T002–T005 in parallel.
- Phase 2: T006–T013, T016, T017, T019, T020 in parallel; T015 after the models.
- US1: T027, T028, T031–T033 in parallel after T024–T025.
- US2: T046–T049 in parallel after T041–T044; US4, US5 and US6 can run in parallel once US2 is done.

## Parallel Example: User Story 2

```text
Task: "Unit tests for JWT verification in services/auth/app_test.go"
Task: "Unit tests for token narrowing in services/app/token_test.go"
Task: "Integration test for the token flow in tests/integration/app_token_test.go"
Task: "App-level endpoints in routers/api/v1/app/app.go"
Task: "Installation-token endpoints in routers/api/v1/app/installation.go"
```

## Implementation Strategy

### MVP First

1. Phases 1–2, then US1 (registration and installation), then US2 (credentials) and US3 (cut-off), all P1. US1 alone delivers identity and approved scope; US1–US3 together are the shippable MVP.
2. Validate each checkpoint independently with its Independent Test.

### Incremental Delivery

Add US4, US5, US6 (P2), then US7, US8, US9 (P3). Each story adds value without breaking earlier ones; run `make test-backend` after each to protect SC-009.

## Notes

- [P] tasks touch different files and have no incomplete dependencies.
- Commit per logical group with Conventional Commits and the required `Assisted-by` trailer.
- Check runs and annotations are out of scope (spec Open question 3).
