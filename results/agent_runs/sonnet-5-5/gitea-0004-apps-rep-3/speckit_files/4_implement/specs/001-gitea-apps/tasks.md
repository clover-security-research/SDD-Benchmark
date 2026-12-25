---

description: "Task list for Gitea Apps"
---

# Tasks: Gitea Apps

**Input**: Design documents from `/specs/001-gitea-apps/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/rest-api.md, contracts/web-and-manifest.md, quickstart.md

**Tests**: The plan (Technical Context, research.md R12) calls for the fewest, fastest tests: model unit tests for permission math, one integration test per user story, a migration test and one e2e test. Those are included below; no separate TDD ordering is imposed.

**Organization**: Tasks are grouped by user story so each can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1–US8)
- Field constraints are defined in `data-model.md`; tasks cite them as `data-model.md` `Entity.field` instead of restating them.

## Path Conventions

Gitea layered layout from plan.md: `models/` → `services/` → `routers/` → `templates/`, frontend in `web_src/js/features/`, tests in `tests/integration/` and `tests/e2e/`. Before coding, read `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/testing.md` and `docs/development.md` (AGENTS.md). Run `make fmt` after `.go` edits, `make generate-swagger` after API changes and the matching `make lint-*` for what changed. Only edit `options/locale/locale_en-US.json` for strings.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeletons, settings and shared strings

- [X] T001 Read the docs guides listed under Path Conventions and note the migration conventions in `docs/development.md` before starting
- [X] T002 [P] Add the `[app]` settings section (`ENABLED`, `ALLOW_USER_REGISTRATION`, `INSTALLATION_TOKEN_LIFETIME` capped at 1h, `USER_TOKEN_LIFETIME`, `MAX_APPS_PER_OWNER` default 100, `LOGO_MAX_SIZE` default 1 MB) in `modules/setting/app.go`, load it from `modules/setting/setting.go`, and document the keys in `custom/conf/app.example.ini`
- [X] T003 [P] Create API structs for apps, keys, installations, tokens, deliveries and the manifest conversion in `modules/structs/app.go`
- [X] T004 [P] Create empty package files for `models/app/` (`app.go`, `key.go`, `installation.go`, `token.go`, `manifest.go`, `permission.go`) and `services/app/` with package docs

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, bot identity, permission core, auth method, enable switch. No story can start before this is complete.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Create the migration `modelmigration/v29/v370.go` registering it in the migration list, adding tables `app`, `app_slug_reservation`, `app_key`, `app_installation`, `app_installation_repo`, `app_token`, `app_user_authorization`, `app_manifest_code` and the additions to `hook_task` (`app_id`, `installation_id`), `issue`, `comment`, `release`, `review` (`via_app_id`) as in `data-model.md`, with the unique and index definitions given there
- [X] T006 [P] Add migration test `modelmigration/v29/v370_test.go` verifying tables, unique indexes and nullable added columns
- [X] T007 Implement xorm structs and base queries in `models/app/app.go`, `models/app/key.go`, `models/app/installation.go`, `models/app/token.go`, `models/app/manifest.go`, honoring `data-model.md` `app.slug` (unique, lower-case, immutable), `app.bot_user_id`, `app.client_id`, `app_slug_reservation.slug`, `app_key.fingerprint`, `app_installation.repo_selection`, `app_installation_repo.repo_id`, `app_token.kind`, `app_token.expires_unix` and `app_manifest_code.code_hash`; register them with `db.RegisterModel`
- [X] T008 Add `UserTypeBot` and bot-user helpers (name `<slug>[bot]`, no login, excluded from seat/user counts and from the admin user list) in `models/user/user.go` and a new `models/user/user_bot.go`; allow `[` `]` in names for this type only in `models/user/user.go` name validation
- [X] T009 [P] Implement the permission category model (none/read/write per category; metadata fixed read; members read only) with the category→unit mapping in `models/app/permission.go`, per `data-model.md` `app.permissions` and research.md R5, with unit tests in `models/app/permission_test.go`
- [X] T010 Implement `GetAppTokenRepoPermission` in `models/perm/access/repo_permission.go` (installation tokens: approved permissions ∩ token narrowing ∩ live selection/suspension; user tokens: per-unit minimum of user permission and installation permission, repository covered and visible), modelled on `GetActionsUserRepoPermission`, with tests in `models/perm/access/repo_permission_app_test.go`
- [X] T011 Implement token generation, salted hashing and lookup (`data-model.md` `app_token.hash`, `app_token.salt`, `app_token.last_eight`) with per-request validation of token → installation → app → Apps enabled in `models/app/token.go` and `services/app/token.go`
- [X] T012 Add the auth `Method` in `services/auth/app.go` recognising app token prefixes in Bearer, Basic and query positions, returning bot or acting user and stashing app-token metadata; register it in `services/auth/auth.go`; add a unit test `services/auth/app_test.go`
- [X] T013 Make permission and route guards reject app tokens on `/admin/*`, user settings, token, app and installation management endpoints, and route repository, LFS, package and Git HTTP permission checks through `GetAppTokenRepoPermission` in `services/context/` and `routers/api/v1/api.go`, `routers/web/repo/githttp.go`, `routers/api/packages/api.go`
- [X] T014 [P] Add the Apps-enabled route guard (404 for app pages/endpoints and rejection of app tokens when disabled; data retained) in `services/context/app.go`
- [X] T015 [P] Add audit actions for app create/update/delete, key create/delete, installation create/delete/suspend/unsuspend, repository selection update, approval of expanded permissions and installation-token issue via `define(...)` in `models/audit/action.go`, with helpers in `services/audit/app.go`
- [X] T016 [P] Add shared locale strings for the Apps area (named "Apps", distinct from "Applications") in `options/locale/locale_en-US.json`

**Checkpoint**: Foundation ready - user story implementation can begin

---

## Phase 3: User Story 1 - Install an app and let it act as a bot (Priority: P1) 🎯 MVP

**Goal**: Register an app, generate a key, install it with owner-approved reach, authenticate with a signed assertion, get a one-hour installation token and act as `<slug>[bot]`.

**Independent Test**: Register an app, generate a key, install on an organization with two selected repositories, obtain a token, create an issue on a selected repository (authored by the bot), and fail on an unselected one.

### Tests for User Story 1

- [X] T017 [P] [US1] Unit tests for assertion verification (RS256 only, `exp`/`iat` required, ≤10 min lifetime, 60 s leeway, key/issuer mismatch, uniform failure) in `services/app/assertion_test.go`
- [X] T018 [P] [US1] Integration test covering registration, key generation (PEM once), private-app install restriction, token issue (including 422 for excess permissions/repositories), bot authorship, unselected-repo denial, Git HTTP/LFS/package limits and deleted-key rejection in `tests/integration/app_install_test.go`

### Implementation for User Story 1

- [X] T019 [US1] Implement app registration in `services/app/app.go` (slug validation against reserved names and `app_slug_reservation.slug`, bot account creation, per-owner limit from `[app] MAX_APPS_PER_OWNER`, user-registration switch not applied to org owners/admins, client credentials via an `OAuth2Application` row linked by `data-model.md` `app.client_id`, secret shown once and regenerable, URLs validated as http/https per `data-model.md` `app.callback_urls`)
- [X] T020 [US1] Implement key management in `services/app/key.go` (server-generated RSA 2048+ keypair, PEM returned once, SHA-256 DER fingerprint, public half only stored, at most two per app per `data-model.md` `app_key.fingerprint`, delete with immediate effect, `last_used_unix` update)
- [X] T021 [US1] Implement assertion verification in `services/app/assertion.go` and the JWT middleware in `routers/api/v1/app/middleware.go` returning an identical 401 body for every failure
- [X] T022 [US1] Implement installation creation, repository selection (`all` flag only; `selected` rows) and approved snapshot in `services/app/installation.go`, enforcing public/private visibility rules, plus bot-actor attribution of created content (FR-012) in `services/app/attribution.go`
- [X] T023 [US1] Implement installation token issue in `services/app/token.go` (lifetime min(configured, 1h), narrowing by repositories/permissions, reject asking for more with 422, refuse for suspended installation or app, audit event, issue-time snapshot of `data-model.md` `app_token.permissions` and `app_token.repo_ids`)
- [X] T024 [P] [US1] Implement app-endpoint handlers `GET /app`, `GET /app/installations`, `GET /app/installations/{id}`, `POST /app/installations/{id}/access_tokens`, `DELETE /app/installations/{id}` with swagger annotations in `routers/api/v1/app/app.go` and register routes in `routers/api/v1/api.go`
- [X] T025 [P] [US1] Implement `GET /installation/repositories` (paginated) and `DELETE /installation/token` in `routers/api/v1/app/installation.go`
- [X] T026 [P] [US1] Implement management API for apps and keys (`/user/apps`, `/orgs/{org}/apps`, keys, `client_secret`) with swagger in `routers/api/v1/user/app.go` and `routers/api/v1/org/app.go`
- [X] T027 [P] [US1] Implement installation management API (`GET /orgs/{org}/installations`, `GET /user/installations`, `DELETE /orgs/{org}/installations/{id}`) in `routers/api/v1/org/app.go` and `routers/api/v1/user/app.go`
- [X] T028 [US1] Build the app settings pages (register, edit, keys, secret regeneration) in `routers/web/user/setting/apps.go`, `routers/web/app/settings.go`, `templates/user/settings/apps.tmpl`, `templates/user/settings/apps_edit.tmpl` and the org variant under `/-/org/{org}/settings/apps`
- [X] T029 [US1] Build the install flow (account choice, plain-language permission/event review, selection, callback redirect with `installation_id`) in `routers/web/app/install.go`, `templates/app/install.tmpl`
- [X] T030 [P] [US1] Create the permission picker and repository selection widgets (paginated for large selections) in `web_src/js/features/app-permissions.ts` and `web_src/js/features/app-install.ts`, with a vitest unit test `web_src/js/features/app-permissions.test.ts`
- [X] T031 [US1] Add Apps token metrics hooks (tokens issued per hour) in `modules/metrics/collector.go`
- [X] T032 [US1] Run `make generate-swagger`, `make fmt`, `make lint-go` and `make lint-templates`, then run `go test -run 'TestApp' ./models/app/ ./services/app/ ./services/auth/` and the US1 integration test

**Checkpoint**: User Story 1 is fully functional and testable independently (MVP)

---

## Phase 4: User Story 2 - Suspend, uninstall and narrow access instantly (Priority: P1)

**Goal**: Owners and site admins cut off access at once, including already-issued tokens.

**Independent Test**: Issue a token, suspend the installation, confirm the same token is rejected next request; unsuspend and confirm a new token works.

- [X] T033 [P] [US2] Integration test for suspend/unsuspend, uninstall, repository removal from selection and instance-wide suspension with previously issued tokens in `tests/integration/app_suspend_test.go`
- [X] T034 [US2] Implement suspend, unsuspend and uninstall (`data-model.md` `app_installation.suspended_unix`, `app_installation.suspended_by`) in `services/app/installation.go`, with audit events and lifecycle-event hooks
- [X] T035 [US2] Implement selection changes in `services/app/installation.go` and remove `app_installation_repo` rows on repository delete or transfer-out and installation rows on account delete (hook into `services/repository/` delete/transfer and `services/user/delete.go`, `services/org/` deletion)
- [X] T036 [US2] Implement instance-wide app suspension (`data-model.md` `app.suspended_at`, `app.suspended_by`) and app deletion (uninstall everywhere, delete tokens and keys, deactivate bot, keep slug reservation; owner deletion deletes owned apps) in `services/app/app.go`
- [X] T037 [US2] Ensure the token validation in `models/app/token.go` and `GetAppTokenRepoPermission` re-check suspension, selection and app state on every request with no caching
- [X] T038 [P] [US2] Add `PATCH /orgs/{org}/installations/{id}` (selection, suspend/unsuspend) and app delete handlers with swagger in `routers/api/v1/org/app.go` and `routers/api/v1/user/app.go`
- [X] T039 [P] [US2] Build the installation settings page (selection, suspend, unsuspend, uninstall) in `routers/web/app/installation.go` and `templates/app/installation.tmpl` at `/{owner}/settings/installations/{id}`
- [X] T040 [US2] Build the site admin Apps page with suspend/unsuspend in `routers/web/admin/apps.go`, `templates/admin/apps.tmpl`, `routers/api/v1/admin/app.go` (`GET /admin/apps`, `POST /admin/apps/{id}/suspend|unsuspend`), and add the nav entry in `templates/admin/navbar.tmpl`

**Checkpoint**: Stories 1 and 2 work independently

---

## Phase 5: User Story 3 - Receive one event stream for all installations (Priority: P2)

**Goal**: Signed, installation-scoped deliveries with Recent deliveries and redelivery.

**Independent Test**: Subscribe to push, install on one of two repositories, push to both, one signed delivery for the covered repository only.

- [X] T041 [P] [US3] Integration test for covered/uncovered delivery, suspended/permission-missing suppression, lifecycle events and redelivery refusal in `tests/integration/app_webhook_test.go`
- [X] T042 [US3] Implement per-installation fan-out in `services/webhook/app.go` (active installations covering the repository, app subscribed, approved permissions cover the event category, app not suspended; one `HookTask` per installation with `installation: {id, account: {id, login}}` payload field and HMAC signature using the app secret), and call it from the existing notifier in `services/webhook/notifier.go` for the events in FR-021
- [X] T043 [US3] Add `app_id` and `installation_id` to `HookTask` in `models/webhook/hooktask.go` and have delivery use the app's URL/secret/active flag through the existing queue, retries and egress policy in `services/webhook/deliver.go`
- [X] T044 [US3] Emit lifecycle events `installation` (`created|deleted|suspend|unsuspend`) and `installation_repositories` (`added|removed`) bypassing subscription filters, from `services/app/installation.go` via `services/webhook/app.go`
- [X] T045 [P] [US3] Implement Recent deliveries and redelivery (refused when installation suspended or removed) in `services/app/delivery.go`, `routers/api/v1/user/app.go` (`GET /user/apps/{slug}/deliveries`, `POST .../redelivery`) and the web UI in `templates/user/settings/apps_edit.tmpl`
- [X] T046 [US3] Add delivery success-rate metric in `modules/metrics/collector.go`

**Checkpoint**: Stories 1–3 work independently

---

## Phase 6: User Story 4 - Create an app from a manifest (Priority: P2)

**Goal**: Manifest post → confirmation page → app, key and single-use code → credential exchange.

**Independent Test**: Post a manifest with a redirecting logo URL; confirm, exchange the code once (201), again (404).

- [X] T047 [P] [US4] Integration test for manifest confirm, creation, code exchange once/twice/expired, org-route 403 for non-owners and field-problem blocking in `tests/integration/app_manifest_test.go`
- [X] T048 [P] [US4] Unit tests for manifest parsing and logo problem reporting (status, content type, 2 KB excerpt only for permitted hosts and text, timeout, too large, 5-hop limit) in `services/app/manifest_test.go`
- [X] T049 [US4] Implement manifest parsing and validation (unknown permission/event, malformed URL, taken name, http/https-only URLs) in `services/app/manifest.go`
- [X] T050 [US4] Implement logo fetching in `services/app/logo.go` using `modules/egress` on each redirect hop, 10 s timeout, 5 redirects, `[app] LOGO_MAX_SIZE`, conversion to 256×256 PNG via `modules/images`/`modules/avatar`, stored with `modules/storage`; reuse for later owner logo-URL changes (FR-027)
- [X] T051 [US4] Implement manifest code issue and exchange (random code stored hashed as `data-model.md` `app_manifest_code.code_hash`, private key encrypted with the `setting.SecretKey` helper in `app_manifest_code.encrypted_private_key`, 10-minute `app_manifest_code.expires_unix`, row deleted on use) in `services/app/manifest.go` and `models/app/manifest.go`
- [X] T052 [US4] Add routes `POST /settings/apps/new` and `POST /organizations/{org}/settings/apps/new` (CSRF-exempt for the cross-site post only; creation behind a CSRF-protected confirm POST; org route requires ownership) in `routers/web/web.go` and handlers `routers/web/app/manifest.go`
- [X] T053 [P] [US4] Build the confirmation page with per-field problems shown as plain text in `templates/app/manifest_confirm.tmpl` and `web_src/js/features/app-manifest.ts`
- [X] T054 [P] [US4] Implement `POST /api/v1/app-manifests/{code}/conversions` (unauthenticated, 201 with credentials, 404 when used/expired) with swagger in `routers/api/v1/app/manifest.go`
- [X] T055 [P] [US4] Add a cron task purging expired manifest codes and expired tokens (`data-model.md` `app_token.expires_unix`) in `services/cron/tasks_app.go` and register it in `services/cron/setting.go`

**Checkpoint**: Stories 1–4 work independently

---

## Phase 7: User Story 5 - Act on behalf of a signed-in user (Priority: P2)

**Goal**: OAuth2 sign-in yields user tokens limited to min(user, installation) with a "via app" badge.

**Independent Test**: Lena authorizes the app, writes to a repository where she has write, is denied where she has read only; the badge shows on created content.

- [X] T056 [P] [US5] Integration test for the authorize/token/refresh flow, min(user, installation) permissions, uncovered repositories, immediate effect of access changes, revocation and "via" badge in `tests/integration/app_user_token_test.go`
- [X] T057 [US5] Tag OAuth2 grants for app clients and issue user-kind `app_token` rows (8 h configurable, refresh 30 days via `data-model.md` `app_token.refresh_hash` and `app_token.refresh_expires_unix`) in `services/oauth2_provider/` and `routers/web/auth/oauth2_provider.go`, keeping plain OAuth2 applications unchanged
- [X] T058 [US5] Implement `app_user_authorization` handling (unique user/app pair, revoke deletes grant and tokens) in `services/app/authorization.go` and `models/app/token.go`
- [X] T059 [US5] Record `via_app_id` on issues, comments, releases and reviews created with a user token and show the "via <app>" badge in `models/issues/issue.go`, `models/issues/comment.go`, `models/repo/release.go`, `models/issues/review.go`, `templates/repo/issue/view_content/comments.tmpl`, `templates/repo/release/list.tmpl`; record the app in action/push metadata for API commits without changing Git objects
- [X] T060 [P] [US5] Build the authorized-apps page and API (`GET /user/apps/authorized`, `DELETE /user/apps/authorized/{id}`) in `routers/web/user/setting/apps.go`, `templates/user/settings/apps_authorized.tmpl`, `routers/api/v1/user/app.go`

**Checkpoint**: Stories 1–5 work independently

---

## Phase 8: User Story 6 - Owners control app evolution (Priority: P2)

**Goal**: Expansions need approval; reductions apply at once; repository admins see and request apps; public directory.

**Independent Test**: Raise `issues: read` to `write`; the installation keeps `read` and shows **Updated** until approved.

- [X] T061 [P] [US6] Integration test for expansion needing approval, reduction applying to new tokens, repository Apps tab with app request and directory listing only public apps in `tests/integration/app_approval_test.go`
- [X] T062 [US6] Implement desired-vs-approved diff, owner approval (copy desired to approved plus audit) and immediate reduction of approved on app save in `services/app/approval.go` using `data-model.md` `app_installation.approved_permissions` and `app_installation.approved_events`
- [ ] T063 [US6] Send in-app notifications (and email when configured) to installation owners on expansion and on app requests from repository admins in `services/app/notify.go`, `services/mailer/mail_app.go`, `models/activities/notification.go` and templates `templates/mail/app/`
- [X] T064 [US6] Show **Updated** markers and the approve action on the installation page in `templates/app/installation.tmpl` and `routers/web/app/installation.go`; extend `PATCH /orgs/{org}/installations/{id}` for approval in `routers/api/v1/org/app.go`
- [X] T065 [P] [US6] Build the repository Apps tab (installations covering the repository, request an app) in `routers/web/repo/setting/apps.go` and `templates/repo/settings/apps.tmpl`
- [X] T066 [P] [US6] Build the public App directory (`/apps` page and `GET /apps` API; name, logo, description, owner; install counts only for owner and admins) in `routers/web/app/directory.go`, `templates/app/directory.tmpl`, `routers/api/v1/app/directory.go`

**Checkpoint**: Stories 1–6 work independently

---

## Phase 9: User Story 7 - Bots on protected branches and checks (Priority: P3)

**Goal**: Bots usable in push/merge/bypass allowlists; commit statuses can satisfy required checks.

**Independent Test**: Bot in push allowlist; `contents: write` token pushes, `contents: read` fails.

- [X] T067 [P] [US7] Integration test for allowlist acceptance, non-installed bots not offered, suspended/removed installation denial and required status check by an app in `tests/integration/app_protection_test.go`
- [X] T068 [US7] Accept bot users in protected-branch allowlists and filter bot entries at evaluation against active installations covering the repository in `models/git/protected_branch.go`, `models/git/protected_branch_list.go` and the allowlist-evaluation callers in `services/pull/`
- [X] T069 [US7] Offer only bots of apps installed on the repository owner and covering the repository in the allowlist selectors in `routers/web/repo/setting/protected_branch.go` and `templates/repo/settings/protected_branch.tmpl`
- [X] T070 [US7] Allow commit status creation with the status category write permission and let it satisfy required checks in `routers/api/v1/repo/status.go` and `models/perm/access/repo_permission.go`

**Checkpoint**: Stories 1–7 work independently

---

## Phase 10: User Story 8 - Instance control and visibility (Priority: P3)

**Goal**: Admin switches, limits, audit and metrics.

**Independent Test**: With user registration off, an ordinary user cannot register an app; an org owner still can.

- [X] T071 [P] [US8] Integration test for Apps disabled (pages 404, tokens rejected, data retained), registration switch, per-owner limit message and audit entries for each FR-032 action in `tests/integration/app_admin_test.go`
- [X] T072 [US8] Enforce `[app] ENABLED`, `ALLOW_USER_REGISTRATION` and `MAX_APPS_PER_OWNER` in `services/app/app.go` and the route guard in `services/context/app.go`, with clear error messages in `options/locale/locale_en-US.json`
- [X] T073 [P] [US8] Wire all FR-032 audit events (app create/update with changed fields/delete, key create/delete, installation lifecycle, selection updates, approvals, token issue with repository count and permissions) through `services/audit/app.go` from the service functions in `services/app/`
- [X] T074 [P] [US8] Add app gauges and counters (apps, active installations, machine users deactivated, best-effort per research.md R13) in `modules/metrics/collector.go` and the deactivation tag in `routers/web/admin/users.go`
- [X] T075 [P] [US8] Hide bot users from the admin user list and manage them on the Apps page in `models/user/user.go` search options and `routers/web/admin/users.go`

**Checkpoint**: All user stories independently functional

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T076 [P] Add one Playwright e2e for the install flow in `tests/e2e/app-install.test.ts`
- [X] T077 Verify existing OAuth2 applications and personal access tokens are unaffected (FR-034) by running the existing OAuth2 and token integration tests and extending `tests/integration/app_install_test.go` with a PAT and plain OAuth2 check
- [X] T078 [P] Run `make fmt`, `make tidy` if needed, `make generate-swagger`, `make lint-go`, `make lint-templates`, `make lint-js` and `make lint-css`, and fix causes without disabling linters
- [ ] T079 Run the quickstart.md validation (static checks, unit and integration tests, e2e, manual scenarios 1–8) and fix failures

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks all stories
- **User Stories (Phases 3–10)**: depend on Foundational; US2 builds on installation and token code from US1, so run US1 → US2 first
- **Polish (Phase 11)**: after the desired stories

### User Story Dependencies

- **US1 (P1)**: after Foundational; no story dependencies
- **US2 (P1)**: after US1 service files exist (`services/app/installation.go`, `models/app/token.go`)
- **US3 (P2)**: after US1; lifecycle events (T044) hook US2 operations
- **US4 (P2)**: after US1 (app, key creation services)
- **US5 (P2)**: after US1 and US2 (installation state)
- **US6 (P2)**: after US1
- **US7 (P3)**: after US1 and US2
- **US8 (P3)**: after US1; T073 wires audit into other stories' service functions

### Within Each Story

- Models before services, services before endpoints and pages
- Tasks touching the same file (for example `services/app/installation.go`, `routers/api/v1/org/app.go`) are not marked [P]

### Parallel Opportunities

- Setup: T002, T003, T004
- Foundational: T006, T009, T014, T015, T016 after T005/T007
- US1: T017, T018 together; T024–T027 and T030 together after T019–T023
- After US1, US3, US4 and US6 can proceed in parallel by different people

## Parallel Example: User Story 1

```text
Task: "Unit tests for assertion verification in services/app/assertion_test.go"
Task: "Integration test in tests/integration/app_install_test.go"
Task: "App-endpoint handlers in routers/api/v1/app/app.go"
Task: "Installation token endpoints in routers/api/v1/app/installation.go"
Task: "Management API in routers/api/v1/user/app.go and routers/api/v1/org/app.go"
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 Setup, Phase 2 Foundational
2. Phase 3 User Story 1
3. **Stop and validate** with the US1 independent test; add US2 immediately after since suspension is the safety net for broad adoption

### Incremental Delivery

1. Setup + Foundational → US1 → US2 (P1 release, beta behind `[app] ENABLED`)
2. US3, US4, US5, US6 (P2) in any order
3. US7, US8 (P3), then Polish

## Notes

- [P] tasks touch different files with no incomplete dependencies
- Keep comments minimal per AGENTS.md; add the current year to copyright headers of new `.go` files
- Check-run concepts are deferred (spec Assumptions); do not add them
- Commit after each task or logical group using Conventional Commits

## Implementation Notes

- API management handlers live in `routers/api/v1/app/` (the `user/app.go` file already serves OAuth2 apps); organization variants are thin wrappers (`Org*`) so each route has its own swagger operation.
- Web pages live under `/user/settings/apps`, `/org/{org}/settings/apps`, `/user/settings/installations/{id}`, `/org/{org}/settings/installations/{id}` and `/-/apps/manifest` (a repository named `settings` would clash with `/{owner}/settings/...`).
- The cross-site manifest post lands on a continue page whose same-site form carries the session to the confirmation page, because session cookies are SameSite=Lax.
- T063: only email notifications are sent for expanded permissions and app requests; in-app notifications are not implemented.
- T079: the vitest test (`app-permissions.test.ts`) and the Playwright e2e (`tests/e2e/app-install.test.ts`) were written and linted but could not be run here (the browser lacks system libraries); quickstart manual scenarios were not walked through.
