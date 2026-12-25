# Tasks: Gitea Apps

**Input**: Design documents from `/specs/001-gitea-apps/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. `plan.md` (Testing) and `research.md` R-16 name the unit, integration, migration and e2e tests to write, and `quickstart.md` lists them by name. Keep each test to the fewest cases that cover its behaviour.

**Organization**: Tasks are grouped by user story (spec.md priorities P1 to P3) so each story can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to (US1 to US9)
- Every task names the file it changes. `data-model.md` is cited as `data-model.md` `Entity.field` where a constrained field is implemented.

## Path Conventions

Gitea is a single Go module at the repository root. New domain code lives in `models/app/`, `services/app/`, `services/auth/app.go`, `routers/api/v1/app/`, `routers/web/app/` and `templates/app/`. Changes to shared code are limited to the hooks listed in `plan.md` (Source Code).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Instance settings, the logo storage bucket and the shared request and response types that every story uses.

- [X] T001 Add the `[apps]` section to `custom/conf/app.example.ini` with `ENABLED`, `ALLOW_USER_APPS`, `MAX_APPS_PER_OWNER`, `INSTALLATION_TOKEN_LIFETIME`, `USER_TOKEN_LIFETIME` and `LOGO_MAX_SIZE` and their defaults from research.md R-13 (FR-001, FR-002, FR-011, FR-023, FR-037). Settings are instance-wide only (spec Assumptions).
- [X] T002 Create `modules/setting/app.go` to read the `[apps]` section with the R-13 defaults and cap `INSTALLATION_TOKEN_LIFETIME` at 1 h (FR-011); load it in the same way as the other setting sections.
- [X] T003 [P] Add an `AppLogos` bucket in `modules/storage/storage.go` that mirrors `RepoAvatars` (research.md R-07).
- [X] T004 [P] Create `modules/structs/app.go` with the request and response structs for the app, installation, installation token and manifest conversion bodies listed in `contracts/app-api.md` and `contracts/manifest.md`. Each struct is registered in `routers/api/v1/swagger/` in Phase 12.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, the webhook schema change, event types, audit actions and feature gating. No user story can be completed until this phase is done.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T005 [P] Create `models/app/app.go` with the `App` struct per `data-model.md` `App` (`slug`, `name`, `description`, `homepage_url`, `logo_storage_path`, `owner_id`, `bot_user_id`, `client_id`, `client_secret_hash`, `webhook_secret`, `callback_urls`, `permissions`, `events`, `visibility`, `suspended_unix`, `deleted_unix`) and register it with `db.RegisterModel`.
- [X] T006 [P] Create `models/app/key.go` with the `AppKey` struct per `data-model.md` `App key` (`app_id`, `fingerprint`, `public_key_pem`, `last_used_unix`, `deleted_unix`) and register it with `db.RegisterModel`.
- [X] T007 [P] Create `models/app/installation.go` with the `Installation` and `InstallationRepository` structs per `data-model.md` `Installation` and `Installation repository` (`app_id` with `account_id` as a unique pair, `repository_selection`, `permissions_snapshot`, `events_snapshot`, `updated_marker_unix`, `suspended_unix`, `suspended_by_user_id`, `deleted_unix`; `installation_id` with `repo_id` as a unique pair). Register both with `db.RegisterModel`.
- [X] T008 [P] Create `models/app/installation_token.go` with the `InstallationToken` struct per `data-model.md` `Installation token` (`installation_id`, `token_hash`, `scope`, `repo_ids`, `expires_unix`, `last_used_unix`) and register it with `db.RegisterModel`.
- [X] T009 [P] Create `models/app/manifest_code.go` with the `ManifestCode` struct per `data-model.md` `Manifest code` (`code_hash`, `app_id`, `expires_unix`, `used_unix`) and register it with `db.RegisterModel`.
- [X] T010 Add the `app_id` column (`BIGINT`, default `0`, indexed) to the `Webhook` struct in `models/webhook/webhook.go` per `data-model.md` `Changed existing struct: webhook`, and create the migration `modelmigration/v29/v370.go` with `modelmigration/v29/v370_test.go` following `modelmigration/v29/v369.go`.
- [X] T011 Exclude rows with `app_id > 0` from system, default and repository hook lists in `models/webhook/webhook_system.go` and `models/webhook/webhook.go` (`GetSystemWebhooks`, `GetDefaultWebhooks`, `ListWebhooksByOpts`, and the repository hook list), then confirm the callers in `routers/web/admin/hooks.go` and `services/webhook/webhook.go` do not bypass the filter (research.md R-05 risk).
- [X] T012 [P] Add the `installation`, `installation_repositories`, `check_run` and `member` event types to `modules/webhook/type.go` (research.md R-05).
- [X] T013 [P] Add the app and installation audit actions to `models/audit/action.go`: `app:create`, `app:update`, `app:delete`, `app:key:create`, `app:key:delete`, `app:installation:create`, `app:installation:delete`, `app:installation:suspend`, `app:installation:unsuspend`, `app:installation:repository_selection`, `app:installation:token:create`, `app:suspend` and `app:unsuspend` (FR-043, research.md R-16), with messages in the style of the existing actions.
- [X] T014 Register the app API group in `routers/api/v1/api.go` and the app web group in `routers/web/web.go` only when `[apps] ENABLED` is true, so that disabling the feature removes its routes (research.md R-13).

**Checkpoint**: Foundation ready. The tables exist, webhooks are separated from app hooks, and the feature can be switched off. User story work can now begin.

---

## Phase 3: User Story 1 - Register an app and receive its identity (Priority: P1) 🎯 MVP

**Goal**: A signed-in user registers an app, which gets a bot account `<slug>-bot` (shown as `<slug>[bot]`), client credentials and up to two RSA keys.

**Independent Test**: A signed-in user registers an app, generates a key and sees the app ID, client credentials, bot account and key fingerprint, without installing the app anywhere.

### Tests for User Story 1

- [X] T015 [P] [US1] Unit test `TestAppKeyFingerprint` in `models/app/key_test.go` that checks the fingerprint is `SHA256:` plus base64 of the DER public key (`data-model.md` `AppKey.fingerprint`).
- [X] T016 [P] [US1] Unit test for slug rules and login reservation in `models/app/app_test.go` covering `data-model.md` `App.slug` (lowercase letters, digits and `-`, no leading or trailing `-`, and `<slug>-bot` reserved).
- [X] T017 [P] [US1] Integration test `TestAppRegistration` in `tests/integration/api_app_registration_test.go` covering a taken slug (US1-5), the 100-app limit (US1-6) and a third active key refused (US1-3). Keep it under 2 s.

### Implementation for User Story 1

- [X] T018 [US1] Implement slug validation and reservation in `services/app/slug.go`: `data-model.md` `App.slug` rules apply, and both `<slug>` and `<slug>-bot` must be unused as a user, organization or app login (research.md R-01 records the deviation from the spec's literal `[bot]` login).
- [X] T019 [US1] Create the bot account helper in `models/user/app_bot.go`: a `UserTypeBot` row with login `<slug>-bot`, `prohibit_login` set, display name `<slug>[bot]` and no seat (FR-003, `data-model.md` Bot account, research.md R-10).
- [X] T020 [US1] Implement `CreateApp` in `services/app/app.go`: refuse ordinary users when `ALLOW_USER_APPS` is false (FR-001), enforce `MAX_APPS_PER_OWNER` (FR-002), check `data-model.md` `App.owner_id`, `App.name` and `App.description` (existing repository length limits, locate in code), check `data-model.md` `App.homepage_url` and `App.callback_urls` (absolute `https` or `http` URLs), create the bot in the same transaction as the app, and create the OAuth2 client credentials with the secret hashed as in `models/auth/oauth2.go`.
- [X] T021 [US1] Implement `UpdateApp` and `DeleteApp` in `services/app/app.go`: update name, description, homepage, logo, webhook settings, callback URLs, permissions, events and visibility (FR-005); delete removes keys, installations and tokens and deactivates the bot, and sets `App.deleted_unix` (spec Assumptions). Audit `app:update` with the changed fields and `app:delete`.
- [X] T022 [US1] Implement key generation in `services/app/key.go`: RSA-2048, private key returned once as PKCS#8 PEM, store `AppKey.public_key_pem` and `AppKey.fingerprint` (`data-model.md` `AppKey.fingerprint`). Count and insert in one transaction with a conditional re-check so that no more than two active keys exist (`data-model.md` App key validation, FR-004). Audit `app:key:create`.
- [X] T023 [US1] Implement key deletion in `services/app/key.go` by setting `AppKey.deleted_unix` so the key stops working immediately (FR-004). Audit `app:key:delete`.
- [X] T024 [US1] Add web routes in `routers/web/app/app.go` for register, view, edit, keys create and delete, and delete, with CSRF protection and an owner check (contracts/app-api.md web routes).
- [X] T025 [US1] Create `templates/app/new.tmpl`, `templates/app/view.tmpl` (App ID, client credentials, bot account shown as `<slug>[bot]`) and `templates/app/keys.tmpl` (private key shown once, fingerprint displayed next to the key) following `docs/guidelines-frontend.md`.
- [X] T026 [US1] Add an Apps entry to the user settings navigation in `routers/web/user/setting/` and to the organization settings navigation, linking to the app list and registration page.

**Checkpoint**: User Story 1 is fully functional and testable on its own.

---

## Phase 4: User Story 2 - Owner reviews and installs an app on selected repositories (Priority: P1)

**Goal**: An organization owner reviews an app's permissions and events, then installs it on all or selected repositories. Repository admins see installations and can request an app.

**Independent Test**: An owner installs a public app on an organization with a repository selection, sees the permission summary before confirming, and the app can reach only the chosen repositories.

### Tests for User Story 2

- [X] T027 [P] [US2] E2E test in `tests/e2e/app-install.test.ts` that checks the permission summary is shown before confirmation (US2-1), selected repositories are the only ones covered (US2-2), and the flow finishes under 4 s. Use semantic locators.
- [X] T028 [P] [US2] Integration test `TestAppInstallRules` in `tests/integration/api_app_install_test.go` covering a non-owner refused (US2-4) and a private app refused on an organization (US2-5). Keep it under 2 s.

### Implementation for User Story 2

- [X] T029 [US2] Implement `Install` in `services/app/installation.go`: only owners of the account may install (FR-018); a public app can go to any organization owner or user's own account, and a private app only to the app owner's own account (FR-015, `data-model.md` `Installation` validation); `data-model.md` `Installation.app_id` with `Installation.account_id` is unique; record `installed_by_user_id`, `permissions_snapshot` and `events_snapshot`. Audit `app:installation:create`.
- [X] T030 [US2] Implement `ChangeSelection` in `services/app/installation.go` for `data-model.md` `Installation.repository_selection` values `all` and `selected` (FR-017). For `selected`, write `InstallationRepository` rows with the unique `(installation_id, repo_id)` pair (`data-model.md` `Installation repository`). Audit `app:installation:repository_selection`.
- [X] T031 [US2] Handle repository deletion and transfer in `services/app/installation.go`: remove the repository from `selected` installations and notify the owners (spec edge case). Hook this into the repository delete and transfer services (locate `services/repository/` delete and transfer code). Repositories created later are not added to `selected` installations (`data-model.md` `Installation repository` validation).
- [X] T032 [US2] Create the install route and handler in `routers/web/app/install.go`: GET lists the permissions and events in plain language before anything is confirmed (FR-016), shows the account picker and the repository selection ("All repositories" or "Selected repositories" with a picker); POST creates the installation and redirects to the callback URL.
- [X] T033 [US2] Create `templates/app/install.tmpl` with a radio group for the selection and a multi-select for repositories, using plain Go template controls, not Vue (research.md R-14).
- [X] T034 [US2] Create the public app directory in `routers/web/app/directory.go` and `templates/app/directory.tmpl`, listing apps whose `App.visibility` is `public` and which are not deleted or suspended.
- [X] T035 [US2] Add the repository Apps tab in `routers/web/repo/app.go` and `templates/repo/apps/list.tmpl`: repository admins see the installations that cover the repository and can request an app, which notifies the account owners through the existing notification service (FR-019; locate `services/notify/`).
- [X] T036 [US2] Create the installation list and detail pages for account owners in `routers/web/app/installation.go` and `templates/app/installation.tmpl`. Suspend, uninstall and "Updated" markers are added in User Stories 4 and 8.

**Checkpoint**: User Stories 1 and 2 both work independently.

---

## Phase 5: User Story 3 - App authenticates and acts as its bot with short-lived tokens (Priority: P1)

**Goal**: An app signs a short-lived JWT with its key, lists its installations and requests a one-hour, narrowable installation token that acts as its bot on API, Git, LFS and packages.

**Independent Test**: An app with a key and one installation requests a token, performs an API call and a Git clone within the token's limits, and sees that the token expires within one hour.

### Tests for User Story 3

- [X] T037 [P] [US3] Unit test `TestAppJWTValidation` in `services/auth/app_test.go` covering a wrong key refused, `exp` more than 10 minutes after `iat` refused, a token expired less than 60 s ago accepted, one expired longer ago refused, and either active key accepted (FR-006, US3-2, US3-8).
- [X] T038 [P] [US3] Unit test for narrowing in `services/app/token_test.go`: a subset of repositories and permissions is accepted, anything outside is refused with the 422 error (FR-010, US3-5, US3-6).
- [X] T039 [P] [US3] Integration test `TestAppInstallationToken` in `tests/integration/api_app_token_test.go` covering expiry at most one hour (SC-004), 422 for a repository outside the installation, a narrowed token refused on another repository over API and Git (SC-005), and 401 after revocation. Keep it under 2 s.

### Implementation for User Story 3

- [X] T040 [US3] Implement app JWT verification in `services/auth/app.go`: RS256 with `github.com/golang-jwt/jwt/v5`, `iss` is the App ID, `exp` at most `iat + 600`, 60 s clock skew, tried against each active `AppKey` of the app (`data-model.md` `App key`, two at most). Update `AppKey.last_used_unix` on success. Return a generic 401 (`contracts/app-api.md`, research.md R-02).
- [X] T041 [US3] Register the app JWT method in `services/auth/group.go` so it is accepted only on `/app` routes (`contracts/app-api.md` authentication table).
- [X] T042 [US3] Implement `IssueInstallationToken` in `services/app/token.go`: refuse a suspended or deleted installation (403, FR-014) and a suspended app (403, FR-020); compute the scope from the app permissions and the installation selection at issue time (FR-009, research.md R-04 `AccessTokenScopeCategory`), store it in `data-model.md` `InstallationToken.scope`; check the repository subset against `data-model.md` `InstallationToken.repo_ids` and the permission subset, returning 422 on violation (FR-010); set `data-model.md` `InstallationToken.expires_unix` to now plus `min(INSTALLATION_TOKEN_LIFETIME, 1h)` (FR-011); create an opaque token with a fixed prefix and store only `InstallationToken.token_hash` (`data-model.md` `InstallationToken.token_hash`, research.md R-03). Audit `app:installation:token:create` with the repository count and permissions.
- [X] T043 [US3] Implement `RevokeInstallationToken` in `services/app/token.go` by deleting the `InstallationToken` row for the presented token (FR-013).
- [X] T044 [US3] Implement the installation token auth method in `services/auth/app.go`: look up `InstallationToken.token_hash`, check `expires_unix`, read the installation row on every request with no cache (research.md R-03, SC-003), refuse if the installation is suspended or deleted or the app is suspended, set the doer to the bot user, set the narrowed `repo_ids` on the token data (research.md R-04a), and update `last_used_unix`.
- [X] T045 [US3] Verify where the existing repository permission check runs for API, Git over HTTP, LFS and package requests, and add the narrowed repository list check at that same point (research.md R-04a, FR-012, SC-005). Record the location in `research.md` R-04a.
- [X] T046 [US3] Verify in `services/auth/basic.go` and the Git and LFS handlers that HTTP Basic with username `x-access-token` and the installation token as password is accepted (`contracts/app-api.md`), and adjust the handler only if it is not.
- [X] T047 [US3] Add the app API routes: `GET /app` in `routers/api/v1/app/app.go`; `GET /app/installations` (paginated, `X-Total-Count`), `GET /app/installations/{installation_id}` and `POST /app/installations/{installation_id}/access_tokens` in `routers/api/v1/app/installations.go`; and `DELETE /installation/token` in `routers/api/v1/app/token.go`. Register them in `routers/api/v1/api.go` and use the structs from `modules/structs/app.go`.

**Checkpoint**: User Stories 1 to 3 work independently. The app can act as its bot.

---

## Phase 6: User Story 4 - Owner or site admin stops an app at once (Priority: P1)

**Goal**: Owners suspend, unsuspend or uninstall an installation, and site administrators suspend an app instance-wide, with effect on the next request.

**Independent Test**: An owner suspends an active installation, and further requests with its tokens are refused and no events are delivered until it is unsuspended.

### Tests for User Story 4

- [X] T048 [P] [US4] Integration test `TestAppSuspension` in `tests/integration/api_app_suspension_test.go` covering token refusal on the next request after suspension (SC-003), restoration on unsuspend, token refusal after uninstall, and a non-owner refused (US4-5). Keep it under 2 s.

### Implementation for User Story 4

- [X] T049 [US4] Implement `Suspend`, `Unsuspend` and `Uninstall` in `services/app/installation.go`: owners only (FR-018); set `data-model.md` `Installation.suspended_unix` and `Installation.suspended_by_user_id`; uninstall sets `Installation.deleted_unix` and deletes the installation's `InstallationToken` rows (`data-model.md` `Installation` state transitions). Audit `app:installation:suspend`, `app:installation:unsuspend` and `app:installation:delete`.
- [X] T050 [US4] Add suspend, unsuspend and uninstall web actions with CSRF protection in `routers/web/app/installation.go`, and show their state on `templates/app/installation.tmpl`.
- [X] T051 [US4] Implement instance-wide suspend and unsuspend in `services/app/app.go` by setting `App.suspended_unix` (`data-model.md` `App`, FR-020). Audit `app:suspend` and `app:unsuspend`.
- [X] T052 [US4] Create the Site administration Apps page in `routers/web/admin/apps.go` and `templates/admin/apps/list.tmpl`, with suspend and unsuspend controls and install counts visible to site administrators only (spec Open question 1). Register the route in `routers/web/admin/` and add the navigation entry to the admin menu template.

**Checkpoint**: User Stories 1 to 4 work independently. Access can be stopped at once.

---

## Phase 7: User Story 5 - App receives one event stream for all its installations (Priority: P2)

**Goal**: One webhook per app delivers each subscribed event once per covering installation, with an `installation` object, HMAC-SHA256 signing, lifecycle events always delivered, and redelivery.

**Independent Test**: With one installation subscribed to push, a push to a covered repository produces exactly one signed delivery with the `installation` object, and it can be redelivered.

### Tests for User Story 5

- [X] T053 [P] [US5] Unit test in `services/webhook/app_test.go` that checks the `X-Gitea-Signature` header is the hex HMAC-SHA256 of the raw body with the app's webhook secret (FR-029, `contracts/webhook.md`).
- [X] T054 [P] [US5] Integration test `TestAppWebhookFanout` in `tests/integration/api_app_webhook_test.go` covering one delivery per covering installation with the `installation` object (US5-1), no delivery for an unsubscribed event (US5-2), no delivery while suspended (FR-021), and identical payload on redelivery (US5-4). Keep it under 2 s.

### Implementation for User Story 5

- [X] T055 [US5] Encrypt `App.webhook_secret` at rest with the existing secret helper used for other stored secrets (`data-model.md` `App.webhook_secret`; locate the helper in `modules/secret/` or the existing equivalent) in `models/app/app.go`.
- [X] T056 [US5] Implement per-installation fan-out in `services/webhook/app.go`: for each subscribed event and each active installation whose selection covers the event's repository, create one `HookTask` for the app webhook with the `installation` object in the payload (`contracts/webhook.md`, research.md R-05). Skip suspended installations (FR-021).
- [X] T057 [US5] Hook app fan-out into the existing dispatch in `services/webhook/webhook.go` and `services/webhook/notifier.go` for `push`, `create`, `delete`, `pull_request`, `pull_request_review`, `issues`, `issue_comment`, `release`, `status`, `repository`, `check_run` and `member` (FR-027).
- [X] T058 [US5] Enqueue lifecycle events regardless of subscription (FR-031) from `services/app/installation.go`: `installation` with `created`, `deleted`, `suspended` and `unsuspended`, and `installation_repositories` with `added` and `removed`. Their body has `action` and `installation` and no repository payload (`contracts/webhook.md`).
- [X] T059 [US5] Set `X-Gitea-Event`, `X-Gitea-Event-Type`, `X-Gitea-Signature` (HMAC-SHA256 with the decrypted webhook secret) and `X-Gitea-Delivery` for app deliveries in `services/webhook/deliver.go` (`contracts/webhook.md`).
- [X] T060 [US5] Verify that app deliveries use the existing retry path in `services/webhook/deliver.go` and `models/webhook/hooktask.go` without changes (FR-032), and record the result in `research.md` R-05.
- [X] T061 [US5] Create the app webhook settings and recent deliveries page in `routers/web/app/webhook.go` and `templates/app/webhook.tmpl`. Show result and response code per delivery, and redeliver through the existing `ReplayHookTask` (FR-030).

**Checkpoint**: User Stories 1 to 5 work independently. Apps receive events per installation.

---

## Phase 8: User Story 6 - Create a fully configured app from a manifest (Priority: P2)

**Goal**: A developer's website posts a manifest, Gitea shows a confirmation page with the logo, and on confirmation returns a one-time code that is exchangeable once for the credentials.

**Independent Test**: A developer submits a manifest with a reachable logo, confirms, exchanges the code once for credentials, and a second exchange fails.

### Tests for User Story 6

- [X] T062 [P] [US6] Unit test for centre-crop to 256 × 256 in `services/app/logo_test.go` (research.md R-16, spec Assumptions).
- [X] T063 [P] [US6] Integration test `TestAppManifestCode` in `tests/integration/api_app_manifest_test.go` covering one exchange (US6-3), a second exchange refused with 410 (US6-4), an expired code refused with 410, and an unknown code with 404. Keep it under 2 s.
- [X] T064 [P] [US6] E2E test in `tests/e2e/app-manifest.test.ts` covering the confirmation page and the redirect with a one-time code (US6-1, US6-2). Finish under 4 s and use semantic locators.

### Implementation for User Story 6

- [X] T065 [US6] Implement manifest parsing and validation in `services/app/manifest.go` using the fields in `contracts/manifest.md`. Absolute `http` or `https` URLs are required for `url`, `redirect_url`, `callback_urls` and `hook_attributes.url` (`data-model.md` App validation). Return each field error with the value Gitea received (FR-036).
- [X] T066 [US6] Implement the logo fetch in `services/app/logo.go`: use the egress policy from `modules/egress/policies.go` (research.md R-07), up to 5 redirects, a 10 s timeout and a body cap of `[apps] LOGO_MAX_SIZE`. Accept PNG, JPEG, GIF and WebP only, decode them, scale and centre-crop to 256 × 256 with `golang.org/x/image/draw`, and store the result in `storage.AppLogos`, setting `App.logo_storage_path` (FR-037). On failure, report the HTTP status, the content type and the first 2 KB of the response (FR-038).
- [X] T067 [US6] Repeat the logo download in `services/app/app.go` `UpdateApp` when the logo URL changes (FR-037).
- [X] T068 [US6] Keep the pending manifest in the user session until confirmation in `routers/web/app/manifest.go`. `POST /apps/new` takes the `manifest` and `redirect` form fields, and a signed-out developer is sent to sign-in first and returned to the same page (`contracts/manifest.md` section 1). Nothing is created before confirmation, and closing the page creates nothing (spec edge case).
- [X] T069 [US6] Create `templates/app/manifest_confirm.tmpl`, which shows the app as it will be created with its logo, field errors next to each field and logo errors next to the logo field. An app can still be created without a logo when only the logo fails (spec edge case).
- [X] T070 [US6] Implement confirmation in `services/app/manifest.go` and `routers/web/app/manifest.go`: in one flow create the app (T020), its bot (T019) and its first key (T022), and a `ManifestCode` with `code_hash` of a random code and `expires_unix` set to now plus 600 s (`data-model.md` `ManifestCode`, FR-034). Redirect to `redirect_url` with `?code=`.
- [X] T071 [US6] Implement the code exchange in `services/app/manifest.go` as one conditional update, `used_unix = now` where `used_unix = 0` and `expires_unix > now`, and return credentials only when exactly one row changed (research.md R-06, `data-model.md` `ManifestCode.used_unix`).
- [X] T072 [US6] Add the route `POST /api/v1/app-manifests/{code}/conversions` without authentication in `routers/api/v1/app/manifest.go`. It returns 201 with `id`, `slug`, `name`, `client_id`, `client_secret`, `webhook_secret` and `pem`, 404 for an unknown code and 410 for a used or expired one (`contracts/manifest.md` section 3). Register it in `routers/api/v1/api.go`.

**Checkpoint**: User Stories 1 to 6 work independently. Apps can be created from a manifest.

---

## Phase 9: User Story 7 - Act on behalf of a signed-in user (Priority: P2)

**Goal**: Users authorize an app through OAuth2, the app acts with a user-to-server token limited to installed repositories, and content shows a "via app" badge.

**Independent Test**: A user authorizes an app, the app creates a release in a repository covered by an installation and readable by the user, and the release shows the user as author with the badge.

### Tests for User Story 7

- [X] T073 [P] [US7] Integration test `TestAppUserToServerToken` in `tests/integration/api_app_user_token_test.go` covering a token used on a readable repository covered by an installation (US7-3) and refused on a readable repository no installation covers (US7-4). Keep it under 2 s.

### Implementation for User Story 7

- [X] T074 [US7] Check the grant fields in `models/auth/oauth2.go` against `data-model.md` `User authorization`. If the existing grant model covers them, do not add a table. Otherwise add `models/app/user_authorization.go` (research.md R-09). Record the decision in `research.md` R-09.
- [X] T075 [US7] Register each app as an OAuth2 client in `services/app/app.go`, reusing `services/oauth2_provider` with the app's client ID, hashed secret and `App.callback_urls` (FR-022, `data-model.md` `App.client_id`, `App.client_secret_hash`, `App.callback_urls`).
- [X] T076 [US7] Apply the 8 h user-to-server token lifetime from `[apps] USER_TOKEN_LIFETIME` and the 30-day refresh lifetime to app clients. Locate where OAuth2 access-token lifetime is configured (research.md R-09 notes `modules/setting/oauth2.go` has no `EXPIRATION` setting) and set it for app clients only (FR-023).
- [X] T077 [US7] Add a consent page that names the app before any token is issued, reusing the OAuth2 authorization template, in `routers/web/app/oauth.go` (US7-1).
- [X] T078 [US7] Implement the install-scope check in `services/auth/app.go`: a user-to-server token reaches only repositories the user can read and an active installation of the app covers, and carries that installation's permissions (FR-024).
- [X] T079 [US7] Add the `ExtDoerData` credential kind in `models/user/user_extdata.go` that records the app for requests made with a user-to-server token (research.md R-11, FR-025).
- [ ] T080 [US7] Render the "via <app>" badge on releases and issue comments in the existing release and comment templates (research.md R-11 places these in v1 scope).
- [ ] T081 [US7] Render the "via <app>" badge for commits created through the API, issues and reviews (FR-025). Research.md R-11 defers these to a follow-up, which conflicts with FR-025 and SC-007. This task is blocked until a human decides the scope (see Notes).
- [X] T082 [US7] Add the authorized apps list and revoke action to `routers/web/user/setting/applications.go` and its template. Revoking deletes the grant and its tokens so the app's user-to-server tokens stop working (FR-026, US7-6).

**Checkpoint**: User Stories 1 to 7 work independently. Apps can act for users.

---

## Phase 10: User Story 8 - Owners see changes to an app and its installations (Priority: P3)

**Goal**: When an app's permissions or events change, installation owners are notified and the installation page marks the changes as **Updated** until seen.

**Independent Test**: An app owner adds a permission, and an installation owner is notified and sees the change marked as updated.

### Tests for User Story 8

- [X] T083 [P] [US8] Unit test in `services/app/changes_test.go` for the diff of permissions and events between the app and the installation snapshots, including that a webhook-only change produces no diff (FR-041, US8-3).

### Implementation for User Story 8

- [ ] T084 [US8] In `services/app/app.go` `UpdateApp`, compute the permission and event diff. When it is not empty, set `Installation.updated_marker_unix` on each active installation and notify each installation owner in-app and by email with the changes (FR-041, `data-model.md` `Installation.updated_marker_unix`).
- [X] T085 [US8] Mark the changed lines as **Updated** on the installation page from `permissions_snapshot` and `events_snapshot` in `routers/web/app/installation.go` and `templates/app/installation.tmpl`. Clear `updated_marker_unix` when the owner views the page (FR-042).
- [X] T086 [US8] Implement the visibility change in `services/app/app.go` `UpdateApp`: a change from `public` to `private` suspends installations on other accounts with a system reason and notifies their owners. Installations on the app owner's account are unaffected (spec Assumptions, `data-model.md` `Installation` state transitions).

**Checkpoint**: User Stories 1 to 8 work independently. Owners see what changed.

---

## Phase 11: User Story 9 - Release and merge bots work with branch protection and report checks (Priority: P3)

**Goal**: Repository admins can allow an app's bot in branch protection allowlists, and apps with the commit status and check run permission can post results that can be required.

**Independent Test**: A repository admin allows a bot to push to a protected branch and the bot pushes; the same app posts a status that is then listed as a required check.

### Tests for User Story 9

- [ ] T087 [P] [US9] Integration test `TestAppBotBranchProtection` in `tests/integration/api_app_protection_test.go` covering a bot on the push allowlist pushing successfully (US9-1), a bot not on the allowlist refused (US9-2), and a posted status listed as required (US9-3, US9-4). Keep it under 2 s.

### Implementation for User Story 9

- [ ] T088 [US9] Let repository admins add bot accounts of apps installed on the repository owner's account to the push, merge and bypass allowlists in `models/git/protected_branch.go` and the branch protection settings in `routers/web/repo/setting/` (FR-039).
- [ ] T089 [US9] Verify in `models/git/protected_branch.go` and the push and merge paths that the allowlist checks treat a bot doer the same as any user, with no special case added (US9-2). Record the result in `tests/integration/api_app_protection_test.go` from T087.
- [X] T090 [US9] Map the *commit statuses and checks: write* app permission to `AccessTokenScopeCategoryCommitStatus` in `models/auth/access_token_scope.go` (research.md R-04, FR-040).
- [X] T091 [US9] Add `POST /repos/{owner}/{repo}/check-runs` to `contracts/app-api.md` and implement it in `routers/api/v1/repo/` so that check runs are stored as commit status records with the check name as the context. The data model has no check-run table, and spec Open question 3 excludes annotations from 1.29. Record this decision in `research.md` R-04.
- [X] T092 [US9] Show app status contexts in the required status checks list of branch protection in `routers/web/repo/setting/` (FR-040).

**Checkpoint**: All user stories are complete and independently testable.

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Generated API documentation, lint, documentation companion and the quickstart walk-through.

- [X] T093 Register the structs from `modules/structs/app.go` in `routers/api/v1/swagger/` and run `make generate-swagger` and `make swagger-validate` (AGENTS.md, plan.md).
- [ ] T094 [P] Write the concise, user-facing documentation for the `[apps]` options and the app guide for the docs repository (`docs/development.md` requires a companion), without implementation details.
- [X] T095 [P] Run `make fmt`, `make lint-go`, `make lint-templates`, and `make lint-js` and `make lint-css` if TypeScript or CSS changed, then fix the causes of any findings.
- [X] T096 Add the copyright header with the year 2026 to every new `.go` file in `models/app/`, `services/app/`, `services/auth/app.go`, `routers/api/v1/app/`, `routers/web/app/` and `modules/setting/app.go`.
- [ ] T097 Benchmark the per-request `InstallationToken` and `Installation` read next to the existing token checks in `services/auth/` and record the result in `research.md` R-03 (plan.md Performance Goals).
- [X] T098 Verify that `[apps] ENABLED = false` removes the app routes, the Apps tabs and the admin page (research.md R-13), and that app webhooks do not appear on the system or default webhook pages (research.md R-05).
- [X] T099 Verify that every app and installation change writes an audit entry (SC-010) by adding audit-log assertions to `tests/integration/api_app_registration_test.go`, `tests/integration/api_app_install_test.go` and `tests/integration/api_app_suspension_test.go`.
- [ ] T100 Run the manual walk-through in `quickstart.md` section 3 and the e2e commands in section 4, and record the results.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies, can start immediately.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Stories (Phase 3 to 11)**: All depend on Foundational. US3 needs US1 (keys and installations). US4 and US5 need US2 (installations). US6 needs US1 (app creation and keys). US7 needs US3 (installation scope) and US1 (OAuth2 client). US8 needs US1 and US2. US9 needs US3 and US5.
- **Polish (Phase 12)**: Depends on all desired user stories.

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. No story dependency.
- **US2 (P1)**: Starts after Foundational and uses US1 app records. Can run in parallel with US1 once T018 to T022 exist.
- **US3 (P1)**: Needs US1 keys and US2 installations.
- **US4 (P1)**: Needs US2 installations and US3 token checks.
- **US5 (P2)**: Needs US2 installations. Independent of US3 and US4 for the fan-out.
- **US6 (P2)**: Needs US1 creation and key generation. Independent of US2 to US5.
- **US7 (P2)**: Needs US3 and US1.
- **US8 (P3)**: Needs US1 and US2.
- **US9 (P3)**: Needs US3 for installation tokens and US5 for check or status events.

### Within Each User Story

- Tests are written first and must fail before implementation.
- Models before services, services before routes, routes before templates.
- Audit entries are added with the operation they record.

### Parallel Opportunities

- Setup: T003 and T004 run in parallel.
- Foundational: T005 to T009, T012 and T013 touch different files and can run in parallel.
- Each story's test tasks marked [P] can run in parallel.
- After Foundational, US1, US5 and US6 can start in parallel by different developers, and US2 once US1 creation exists.

---

## Parallel Example: User Story 1

```bash
# Launch the tests for User Story 1 together:
Task: "Unit test TestAppKeyFingerprint in models/app/key_test.go"
Task: "Unit test for slug rules in models/app/app_test.go"
Task: "Integration test TestAppRegistration in tests/integration/api_app_registration_test.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (blocks all stories).
3. Complete Phase 3: User Story 1.
4. **STOP and VALIDATE**: Register an app, generate a key and check the bot account, as in `quickstart.md` step 2 and 3.
5. Demo if ready. US1 alone does not let an app act, so the first useful increment is US1 with US2 and US3.

### Incremental Delivery

1. Setup and Foundational: foundation ready.
2. US1: apps can be registered and keyed (MVP).
3. US2 and US3: apps can be installed and act with tokens (first useful release).
4. US4: owners and site admins can stop an app.
5. US5 and US6: event stream and manifests.
6. US7 to US9: user-to-server tokens, change notifications and branch protection.

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks.
- [Story] label maps each task to its user story for traceability.
- Each user story can be completed and tested independently.
- Verify tests fail before implementing them.
- Commit after each task or logical group.
- Stop at any checkpoint to validate that story independently.

### Decisions taken without a human to answer

These are recorded here so a reviewer can change them.

- **Tests included**: `plan.md` and `research.md` R-16 name the tests to write, so test tasks are generated for each story.
- **Repository and hook files**: paths were confirmed by reading the tree, and tasks that depend on a missing path say to locate it first.
- **Check runs (T091)**: stored as commit status records because the data model has no check-run table. Spec Open question 3 supports this scope for 1.29.
- **Manifest state (T068)**: the pending manifest is kept in the user session, because `data-model.md` has no table for it.
- **Bot login (T018)**: `<slug>-bot` as the login, as in `research.md` R-01.
- **Needs a human (T081)**: R-11 defers the "via app" badge for commits, issues and reviews, but FR-025 and SC-007 require it. Left blocked until someone decides.
- **MVP**: the template suggests US1 alone. US1 does not let an app act, so the first useful increment is US1 with US2 and US3.
