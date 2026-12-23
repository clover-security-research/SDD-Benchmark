---

description: "Task list for Gitea Apps"
---

# Tasks: Gitea Apps

**Input**: Design documents from `/specs/001-gitea-apps/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/`, `quickstart.md`

**Tests**: Focused tests are included for the independent test criteria in `spec.md` and the validation scenarios in `quickstart.md`.

**Organization**: Tasks are grouped by user story so each story can be implemented and validated as an increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with tasks touching different files and having no unfinished dependencies.
- **[Story]**: User story label from `spec.md`.
- Every task names the implementation or test file to change.

## Phase 1: Setup

**Purpose**: Register Apps configuration and prepare shared persistence used by the stories.

- [x] T001 Add validated `[apps]` settings and defaults in `modules/setting/apps.go` and `modules/setting/setting.go`, document defaults in `custom/conf/app.example.ini` and `docs/development.md`.

---

## Phase 2: Foundational

**Purpose**: Create the persisted domain and routing base required before story work.

- [x] T002 [P] Define `App` and `AppKey` XORM models and registration in `models/app/app.go`, following `data-model.md` fields `App.owner_id`, `App.bot_user_id`, `App.client_id`, `App.client_secret_hash`, `App.slug`, `App.lower_slug`, `App.callback_urls`, `App.visibility`, `App.requested_permissions`, `App.event_subscriptions`, `App.webhook_secret_encrypted`, `App.state`, `App.permission_version`, `App.event_version`, `App.replaced_bot_user_id`, `AppKey.public_key`, `AppKey.fingerprint`, and the two-active-key limit.
- [x] T003 [P] Define installation, selected-repository, and installation-credential XORM models in `models/app/installation.go` and `models/app/credential.go`, citing `data-model.md` fields `AppInstallation.repository_selection`, `AppInstallation.granted_permissions`, `AppInstallation.approved_permission_version`, `AppInstallation.seen_permission_version`, `AppInstallation.seen_event_version`, `AppInstallationRepository.installation_id`, `AppInstallationRepository.repository_id`, `AppInstallationCredential.token_hash`, `AppInstallationCredential.token_salt`, `AppInstallationCredential.token_last_eight`, `AppInstallationCredential.issued_at`, `AppInstallationCredential.expires_at`, `AppInstallationCredential.repository_selection`, `AppInstallationCredential.permissions`, `AppInstallationCredentialRepository.credential_id`, and `AppInstallationCredentialRepository.repository_id`.
- [x] T004 [P] Define user authorization, user credential, authorization-code, and manifest-conversion XORM models in `models/app/authorization.go` and `models/app/conversion.go`, citing `data-model.md` fields `AppUserAuthorization.callback_url`, `AppUserCredential` token hashes and expiries, `AppAuthorizationCode.code_hash`, `AppAuthorizationCode.callback_url`, `AppAuthorizationCode.state_hash`, `AppAuthorizationCode.expires_at`, `AppAuthorizationCode.used_at`, `AppManifestConversion.code_hash`, `AppManifestConversion.redirect_url`, `AppManifestConversion.state_hash`, `AppManifestConversion.expires_at`, `AppManifestConversion.used_at`, `AppManifestConversion.private_key_encrypted`, and `AppManifestConversion.client_secret_encrypted`.
- [x] T005 [P] Define app delivery and attempt XORM models in `models/app/delivery.go`, citing `data-model.md` fields `AppDelivery.delivery_uuid`, `AppDelivery.event_type`, `AppDelivery.payload_version`, `AppDelivery.redelivery_of_id`, `AppDeliveryAttempt.HTTP status`, `AppDeliveryAttempt.success`, and the bounded request/response metadata and body sample.
- [x] T006 Create and register the Apps schema migration in `modelmigration/v29/v370.go` and `modelmigration/migrations.go`, and add its migration test in `modelmigration/v29/v370_test.go`.
- [x] T007 Register the Apps API route group in `routers/api/v1/api.go` and the Apps web route group in `routers/web/web.go` for the handlers introduced in later story phases.

**Checkpoint**: Apps configuration, model types, migration, and route registration are ready for story implementation.

---

## Phase 3: User Story 1 - Register an app identity (Priority: P1)

**Goal**: Let eligible user and organization owners register and manage an app identity, bot, and signing keys.

**Independent Test**: Register a user-owned and organization-owned app, exercise key creation/removal and owner limits, and verify the bot cannot sign in or consume a billed seat.

### Tests for User Story 1

- [x] T008 [P] [US1] Add registration, owner-limit, key lifecycle, and bot identity coverage in `tests/integration/app_registration_test.go`.

### Implementation for User Story 1

- [x] T009 [US1] Implement transactional user/org ownership checks, unique slug allocation, configured owner limit, and app-bot creation in `services/app/registration.go` and `services/app/bot.go`.
- [x] T010 [US1] Implement key generation, public-key fingerprinting, one-time private-key return, two-active-key enforcement, and immediate revocation in `services/app/keys.go`.
- [x] T011 [US1] Add typed registration, app, and key request/response structs in `modules/structs/app.go` and register their Swagger schemas in `routers/api/v1/swagger/app.go`.
- [x] T012 [US1] Implement user-owned and organization-owned app registration/listing, app metadata update/delete, and key management API handlers in `routers/api/v1/app/app.go` and `routers/api/v1/app/keys.go`.
- [x] T013 [US1] Add app registration, owner settings, metadata, and key-management web handlers in `routers/web/app/app.go` and `routers/web/app/settings.go`.
- [x] T014 [P] [US1] Add app registration, settings, and one-time private-key display templates in `templates/app/new.tmpl`, `templates/app/settings.tmpl`, and `templates/app/keys.tmpl`.
- [x] T015 [US1] Ensure app bots are non-interactive and excluded from billed-user counts in `models/user/user.go` and `services/app/bot.go`.
- [x] T016 [US1] Record app registration, metadata changes, deletion, and key creation/removal in `models/audit/app.go` and `services/app/audit.go`.

**Checkpoint**: Owners can register and manage app identities and keys without creating machine users.

---

## Phase 4: User Story 3 - Review and control an installation (Priority: P1)

**Goal**: Let account owners approve app access to all or selected repositories and manage installation lifecycle.

**Independent Test**: Install a public app, verify owner-only approval and permission review, change repository selection, suspend/resume, and uninstall while checking repository coverage and credential invalidation.

### Tests for User Story 3

- [x] T017 [P] [US3] Add installation, owner authorization, repository selection, suspension, resume, and uninstall coverage in `tests/integration/app_installation_test.go`.
- [x] T018 [P] [US3] Add owner review, install, repository selection, suspension, and uninstall browser coverage in `tests/e2e/app.test.ts`.

### Implementation for User Story 3

- [x] T019 [US3] Implement public directory lookup, private-app owner visibility, account-owner checks, permission approval, repository selection, suspension, resume, and uninstall in `services/app/installation.go`.
- [x] T020 [US3] Implement installation list/create/update/suspend/resume/delete and repository coverage/request API handlers in `routers/api/v1/app/installations.go` and `routers/api/v1/app/repositories.go`.
- [x] T021 [US3] Add typed installation, selected-repository, repository coverage, and app request structs in `modules/structs/app_installation.go` and register their Swagger schemas in `routers/api/v1/swagger/app.go`.
- [x] T022 [US3] Implement public app directory, install review/approval, and owner installation management web handlers in `routers/web/app/directory.go` and `routers/web/app/installations.go`.
- [x] T023 [P] [US3] Add app directory, install review, and installation management templates in `templates/app/directory.tmpl`, `templates/app/install_review.tmpl`, and `templates/app/installations.tmpl`.
- [x] T024 [US3] Add repository app coverage and app-request pages for repository admins in `routers/web/repo/setting/apps.go` and `templates/repo/settings/apps.tmpl`, notifying account owners without granting access.
- [x] T025 [US3] Record installation creation, repository selection changes, suspension, resume, and uninstall in `services/app/installation.go` and `services/app/audit.go`.

**Checkpoint**: An account owner can independently review and control the repositories covered by an installation.

---

## Phase 5: User Story 4 - Authenticate as an app and act within its grant (Priority: P1)

**Goal**: Exchange a signed app assertion for short-lived installation credentials that carry only approved repository and permission grants.

**Independent Test**: Issue a narrowed installation credential and verify allowed and denied API, Git-over-HTTP, LFS, and package operations, expiry, revocation, and app-bot authorship.

### Tests for User Story 4

- [x] T026 [P] [US4] Add app JWT validation, token narrowing, expiry, revocation, and installation grant coverage in `tests/integration/app_credential_test.go`.
- [x] T027 [P] [US4] Add repository, Git HTTP, LFS, and package grant enforcement coverage in `tests/integration/app_credential_access_test.go`.

### Implementation for User Story 4

- [x] T028 [US4] Implement RS256 app assertions, active-key lookup, `kid` validation, and app/feature-state rejection in `services/auth/app.go`.
- [x] T029 [US4] Implement hashed opaque installation credential creation, subset validation, expiry, and explicit revocation in `services/app/credentials.go`.
- [x] T030 [US4] Carry credential kind, app/installation IDs, and narrowed grants in `models/user/user.go` and `services/context/app.go`.
- [x] T031 [US4] Enforce the shared repository and permission grant intersection in `services/context/permission.go` and apply it to API, Git HTTP, LFS, and package access through `routers/api/v1/api.go`, `services/auth/basic.go`, `services/lfs/server.go`, and `services/context/package.go`.
- [x] T032 [US4] Add app identity, installation listing, access-token issue, and token revocation API handlers in `routers/api/v1/app/auth.go` and `routers/api/v1/app/installations.go`.
- [x] T033 [US4] Add installation-token request/response structs and Swagger definitions in `modules/structs/app_credential.go` and `routers/api/v1/swagger/app.go`.
- [x] T034 [US4] Record installation credential issuance and revocation in `services/app/audit.go` without storing or logging bearer values.

**Checkpoint**: Installation credentials act as the app bot and enforce the same grant across supported repository transports.

---

## Phase 6: User Story 2 - Create an app from a manifest (Priority: P2)

**Goal**: Let an owner preview a validated manifest and exchange a short-lived single-use conversion code for app credentials.

**Independent Test**: Preview and confirm a valid manifest, exchange the code once, and verify expiry, replay rejection, field-level validation, secret masking, and logo retrieval limits.

### Tests for User Story 2

- [x] T035 [P] [US2] Add manifest preview, conversion exchange, expiry/replay, validation redaction, and logo retrieval coverage in `tests/integration/app_manifest_test.go`.
- [x] T036 [P] [US2] Add manifest field validation and preview interaction coverage in `web_src/js/features/app/manifest.test.ts`.

### Implementation for User Story 2

- [x] T037 [US2] Implement manifest parsing, field validation, sanitized preview, and corrective error details in `services/app/manifest.go`.
- [x] T038 [US2] Implement egress-protected logo retrieval, redirect/time/size bounds, image validation and resize, local storage, and bounded failure samples in `services/app/logo.go`.
- [x] T039 [US2] Implement atomic ten-minute conversion-code creation and one-time exchange with encrypted temporary credentials in `services/app/conversion.go`.
- [x] T040 [US2] Add manifest preview/confirm web handlers and conversion-code exchange API handler in `routers/web/app/manifest.go` and `routers/api/v1/app/manifest.go`.
- [x] T041 [US2] Add manifest preview/confirmation templates and manifest preview interaction in `templates/app/manifest_preview.tmpl`, `templates/app/manifest_confirm.tmpl`, and `web_src/js/features/app/manifest.ts`.
- [x] T042 [US2] Add typed manifest preview and conversion exchange contracts with Swagger definitions in `modules/structs/app_manifest.go` and `routers/api/v1/swagger/app.go`.

**Checkpoint**: A manifest can be reviewed before creation and its credentials can be returned only once within the conversion window.

---

## Phase 7: User Story 5 - Authorize an app to act for a user (Priority: P2)

**Goal**: Extend the existing consent flow with app user credentials bounded by the user’s access and active installation grants.

**Independent Test**: Authorize and refresh a user credential, verify covered and uncovered repository access and user/app attribution, then revoke consent and confirm rejection.

### Tests for User Story 5

- [x] T043 [P] [US5] Add app consent, code exchange, refresh rotation, repository intersection, attribution, and revocation coverage in `tests/integration/app_user_authorization_test.go`.

### Implementation for User Story 5

- [x] T044 [US5] Extend OAuth authorization and access-token handlers to recognize app clients while preserving existing OAuth2 application behavior in `routers/web/auth/oauth.go` and `services/oauth2_provider/access_token.go`.
- [x] T045 [US5] Implement app authorization-code validation, exact callback matching, hashed/rotating user credentials, configured lifetimes, and revocation in `services/app/user_authorization.go`.
- [x] T046 [US5] Enforce user-readable repository and active installation intersection for user-to-server credentials in `services/context/app.go` and `services/context/permission.go`.
- [ ] T047 [US5] Preserve user authorship and add app attribution for commits, issues, comments, releases, and reviews in `services/repository/commit.go`, `services/issue/issue.go`, `services/issue/comments.go`, `services/release/release.go`, and `services/pull/review.go`.
- [x] T048 [US5] Add app user-authorization revoke and token response contracts in `routers/api/v1/app/user_authorization.go` and `modules/structs/app_authorization.go`.

**Checkpoint**: User credentials are limited by current user access and installation grants and retain both user and app attribution.

---

## Phase 8: User Story 6 - Receive and manage app events (Priority: P2)

**Goal**: Deliver signed installation-aware app events asynchronously and let owners inspect and retry deliveries.

**Independent Test**: Trigger a subscribed event for multiple installations, verify payload identity and HMAC signature, inspect delivery history, retry a failure, and receive permission/event change notices.

### Tests for User Story 6

- [x] T049 [P] [US6] Add event selection, per-installation delivery, signature, lifecycle event, history, and redelivery coverage in `tests/integration/app_delivery_test.go`.

### Implementation for User Story 6

- [x] T050 [US6] Map repository and installation lifecycle events to app subscriptions and queue deliveries asynchronously with HMAC signatures and configured egress checks in `services/webhook/app.go`.
- [x] T051 [US6] Persist delivery attempts, bounded response samples, status, and linked redelivery history in `services/webhook/app_delivery.go`.
- [x] T052 [US6] Implement owner delivery listing and redelivery API handlers in `routers/api/v1/app/deliveries.go`.
- [x] T053 [US6] Add delivery history and retry management web handlers and templates in `routers/web/app/deliveries.go` and `templates/app/deliveries.tmpl`.
- [x] T054 [US6] Notify installation owners by in-app and email channels when app permissions or event subscriptions change, and show pending updates in installation views in `services/app/notifications.go` and `templates/app/installations.tmpl`.

**Checkpoint**: App events and lifecycle changes are visible, signed, queued, and retryable by app owners.

---

## Phase 9: User Story 7 - Manage app safety and repository checks (Priority: P2)

**Goal**: Give site administrators feature-wide control and measures, and let eligible app bots participate in required repository checks and protections.

**Independent Test**: Disable Apps and suspend an app to verify management/authentication/delivery behavior; verify app-bot protection allowlists and required check results; confirm existing OAuth2 applications still work.

### Tests for User Story 7

- [x] T055 [P] [US7] Add Apps enablement, app suspension, admin metrics, audit, protected branch/check, and OAuth2 compatibility coverage in `tests/integration/app_admin_test.go`.

### Implementation for User Story 7

- [x] T056 [US7] Implement site-admin Apps enablement, app suspend/resume, explicit replaced-machine-user association, and aggregate measures in `routers/web/admin/apps.go` and `services/app/admin.go`.
- [x] T057 [P] [US7] Add Apps administration page and configuration controls in `templates/admin/apps/apps.tmpl` and `web_src/js/features/admin/apps.ts`.
- [x] T058 [US7] Include eligible app bots in branch-protection push, merge, and bypass allowlists in `models/git/protected_branch.go` and `routers/web/repo/setting/protected_branch.go`.
- [x] T059 [US7] Enforce app status/check write permissions, identify app-authored status/check results, and allow those contexts as required checks in `models/git/commit_status.go` and `routers/api/v1/repo/status.go`.
- [x] T060 [US7] Complete audit records for app and installation security changes in `models/audit/app.go` and `services/app/audit.go`, preserving actor and target IDs without recording secrets.
- [x] T061 [US7] Enforce global Apps disablement across app management, authentication, and delivery in `services/app/state.go`, `services/auth/app.go`, and `services/webhook/app.go` while retaining existing OAuth2 validation paths in `services/oauth2_provider/access_token.go`.

**Checkpoint**: Administrators control app availability and suspension, app bots integrate with repository checks, and OAuth2 apps retain existing behavior.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Finish generated API documentation and validate the documented end-to-end flows.

- [x] T062 Regenerate and validate API documentation in `templates/swagger/v1-swagger.generated.json` and `templates/swagger/v1-openapi3.generated.json` using the repository Swagger targets.
- [x] T063 Validate registration, installation access, transport denial, manifest exchange, and delivery retry scenarios from `specs/001-gitea-apps/quickstart.md`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Starts immediately; provides settings required by registration, credential, logo, and administrator tasks.
- **Foundational (Phase 2)**: Depends on Setup; defines all domain tables, migration, and route groups and blocks story implementation.
- **User Stories (Phases 3–9)**: Start after Foundation. US1 and US3 can proceed independently; US4 needs app and installation capabilities; US2 needs app creation; US5 needs app clients and installation grants; US6 needs app subscriptions and installations; US7 integrates app state, identities, deliveries, and repository checks.
- **Polish (Phase 10)**: Depends on API implementation and the desired user stories being complete.

### User Story Dependencies

- **US1 (P1)**: Starts after Foundation; no dependency on another story.
- **US3 (P1)**: Starts after Foundation; can be tested using a seeded app and does not require US1 UI/API completion.
- **US4 (P1)**: Depends on US1 app/key identity and US3 installation grants.
- **US2 (P2)**: Depends on US1 app registration and key creation services.
- **US5 (P2)**: Depends on US1 app clients and US3 installation coverage.
- **US6 (P2)**: Depends on US1 app event settings and US3 installations.
- **US7 (P2)**: Depends on US1 app bots; admin delivery measures use US6 records, while protected branch and check support can proceed once the bot identity from US1 exists.

### Parallel Opportunities

- After Foundation, US1 and US3 may proceed in parallel.
- Within US1, registration services and key services touch separate files; templates can proceed alongside handler work after their form contracts are settled.
- Within US3, integration/e2e coverage, installation services, and directory templates are separate work streams after API/UI contracts are agreed.
- US2, US5, and US6 can proceed in parallel once their stated dependencies are complete.
- Within US4, JWT verification, token persistence, and API struct definitions can proceed in parallel; shared permission integration depends on credential context.
- Within US7, administrator controls and branch-protection/check support touch separate areas and can proceed in parallel after app identity is available.

## Parallel Example: User Story 1

```text
T008 registration/key integration coverage
T009 registration and bot services
T010 key lifecycle service
T014 registration and settings templates (after form contracts are agreed)
```

## Parallel Example: User Story 3

```text
T017 installation integration coverage
T018 installation browser coverage
T019 installation service
T023 directory and installation templates (after review fields are agreed)
```

## Parallel Example: User Story 4

```text
T026 app credential integration coverage
T028 app assertion verification
T029 installation credential creation and revocation
T033 credential request/response structs
```

## Parallel Example: User Story 2

```text
T035 manifest integration coverage
T036 manifest preview interaction coverage
T037 manifest validation and preview
T038 logo retrieval and image storage
```

## Parallel Example: User Story 5

```text
T043 user authorization integration coverage
T044 OAuth app-client branch
T045 app authorization-code and credential service
```

## Parallel Example: User Story 6

```text
T049 delivery integration coverage
T050 event mapping and queued delivery
T052 delivery history and retry API
```

## Parallel Example: User Story 7

```text
T055 admin and protected-check integration coverage
T056 site-admin Apps controls and measures
T058 branch-protection app-bot support
T059 app status/check permissions
```

## Implementation Strategy

### MVP First

1. Complete Setup and Foundation.
2. Complete US1 to register an app identity and produce a usable key.
3. Complete US3 to grant the app access to selected repositories.
4. Complete US4 to issue and enforce a scoped installation credential.
5. Validate the independent criteria for those stories; this delivers the smallest useful Apps flow.

### Incremental Delivery

1. Deliver the registration, installation, and installation-credential path (US1, US3, US4).
2. Add manifest setup (US2) and user authorization (US5).
3. Add app events and delivery management (US6).
4. Add administrator control, measures, branch protections, and required checks (US7).
5. Validate cross-story behavior with `quickstart.md` and retain existing OAuth2 application behavior.
