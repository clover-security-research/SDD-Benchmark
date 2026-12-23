---
description: "Task list for Gitea Apps implementation"
---

# Tasks: Gitea Apps

**Input**: Design documents from `/specs/001-gitea-apps/`

**Prerequisites**: `plan.md`, `spec.md`, `data-model.md`, `contracts/apps-api.md`, `research.md`, `quickstart.md`

**Tests**: The specification's mandatory user scenarios and the plan's Go, migration, Vitest, and Playwright coverage call for focused tests. Test tasks are listed before their story's implementation tasks.

**Organization**: Tasks are grouped by user story so each increment can be implemented and validated independently.

## Phase 1: Setup

**Purpose**: Establish the core app persistence types.

- [X] T001 Define App and AppKey persistence records in `models/app/app.go` and `models/app/app_key.go`; use `data-model.md` for `App.OwnerID`, `App.Slug`, `App.Name`, `App.Description`, `App.HomepageURL`, `App.LogoPath`, `App.CallbackURL`, `App.WebhookURL`, `App.WebhookSecretEncrypted`, `App.Visibility`, `App.Permissions`, `App.Events`, `App.ClientID`, `App.ClientSecretHash`, `App.CredentialsIssuedUnix`, `App.BotUserID`, `App.SuspendedAt`, `App.DeletedAt`, `App.CreatedUnix`, `App.UpdatedUnix`, `AppKey.AppID`, `AppKey.KeyID`, `AppKey.PublicKey`, `AppKey.Fingerprint`, `AppKey.CreatedUnix`, and `AppKey.RemovedUnix`.

---

## Phase 2: Foundational

**Purpose**: Add shared database and runtime policy foundations required by all stories.

- [X] T002 [P] Define installation, selected-repository, and installation-credential persistence records in `models/app/installation.go`, `models/app/installation_repository.go`, and `models/app/installation_credential.go`; use `data-model.md` for `AppInstallation.AppID`, `AppInstallation.AccountID`, `AppInstallation.InstalledByUserID`, `AppInstallation.RepositoryMode`, `AppInstallation.Status`, `AppInstallation.SuspendedAt`, `AppInstallation.UninstalledAt`, `AppInstallation.GrantedPermissions`, `AppInstallation.CreatedUnix`, `AppInstallation.UpdatedUnix`, `InstallationRepository.InstallationID`, `InstallationRepository.RepositoryID`, `InstallationRepository.AddedUnix`, `InstallationCredential.ID`, `InstallationCredential.InstallationID`, `InstallationCredential.AppID`, `InstallationCredential.TokenHash`, `InstallationCredential.TokenSalt`, `InstallationCredential.TokenLastEight`, `InstallationCredential.IssuedByKeyID`, `InstallationCredential.RepositoryMode`, `InstallationCredential.RepositoryIDs`, `InstallationCredential.Permissions`, `InstallationCredential.IssuedUnix`, `InstallationCredential.ExpiresUnix`, and `InstallationCredential.RevokedUnix`.
- [X] T003 [P] Define manifest conversion, user authorization, user credential, and event delivery persistence records in `models/app/manifest_conversion.go`, `models/app/user_authorization.go`, `models/app/user_credential.go`, and `models/app/event_delivery.go`; store user access and refresh credentials as separate salted hashes with issue, expiry, and revocation timestamps, using eight-hour and 30-day defaults from `data-model.md`; use that document for `ManifestConversion.AppID`, `ManifestConversion.CodeHash`, `ManifestConversion.CodeSalt`, `ManifestConversion.CodeLastEight`, `ManifestConversion.ExpiresUnix`, `ManifestConversion.ConsumedUnix`, `UserAuthorization.ID`, `UserAuthorization.AppID`, `UserAuthorization.UserID`, `UserAuthorization.GrantedScopes`, `UserAuthorization.CreatedUnix`, `UserAuthorization.RevokedUnix`, `AppEventDelivery.ID`, `AppEventDelivery.AppID`, `AppEventDelivery.InstallationID`, `AppEventDelivery.EventType`, `AppEventDelivery.EventAction`, `AppEventDelivery.Payload`, `AppEventDelivery.PayloadVersion`, `AppEventDelivery.Status`, `AppEventDelivery.AttemptCount`, `AppEventDelivery.RequestTime`, `AppEventDelivery.ResponseStatus`, `AppEventDelivery.ResponseBodyExcerpt`, `AppEventDelivery.CreatedUnix`, and `AppEventDelivery.UpdatedUnix`.
- [X] T004 Add the Gitea Apps tables and indexes in `modelmigration/v29/v370.go` and register migration 370 in `modelmigration/migrations.go` after persistence types are defined.
- [X] T005 [P] Implement runtime app policy defaults, validation, persistence accessors, and cache invalidation in `models/system/app_policy.go`; use `data-model.md` as the source for `InstanceAppPolicy.AppsEnabled`, `InstanceAppPolicy.UserRegistrationEnabled`, `InstanceAppPolicy.MaxAppsPerOwner`, `InstanceAppPolicy.LogoMaxBytes`, `InstanceAppPolicy.InstallationCredentialLifetime`, and `InstanceAppPolicy.UserAccessCredentialLifetime`.

**Checkpoint**: Shared persistence and policy primitives are ready for story work.

---

## Phase 3: User Story 1 - Register an app (Priority: P1) 🎯 MVP

**Goal**: Let user and organization owners create, configure, and delete app identities, including manifest-based registration.

**Independent Test**: Register an app through owner settings and a valid manifest; confirm its owner can view settings and bot identity and retrieve the initial private key only once.

### Tests for User Story 1

- [X] T006 [P] [US1] Cover registration, owner limits, slug conflicts, key lifecycle, manifest exchange, and app deletion in `tests/integration/app_registration_test.go`.
- [X] T007 [P] [US1] Cover owner registration and manifest preview/exchange flows in `tests/e2e/apps_registration.test.ts`.

### Implementation for User Story 1

- [X] T008 [US1] Implement logo fetching with a ten-second timeout and at most five redirects, image normalization, local storage, and field-specific errors containing response status, content type, and at most the first 2 KB for unusable/oversized responses in `services/app/logo.go` and `modules/egress/app_logo.go`; follow `data-model.md` for `App.LogoPath` and `InstanceAppPolicy.LogoMaxBytes`.
- [X] T009 [US1] Implement owner registration, atomic slug reservation and bot creation, app limits, validation/editing of app details, permissions, events, visibility, callback and webhook settings, key generation/removal with a two-active-key limit, and deletion that immediately ends installations and app access in `services/app/registration.go`; generate and store the webhook secret encrypted, validate RSA key size/fingerprint, and follow `data-model.md` for `App.OwnerID`, `App.Slug`, `App.Name`, `App.Description`, `App.HomepageURL`, `App.CallbackURL`, `App.WebhookURL`, `App.WebhookSecretEncrypted`, `App.Visibility`, `App.Permissions`, `App.Events`, `App.BotUserID`, `App.DeletedAt`, `AppKey.KeyID`, `AppKey.PublicKey`, `AppKey.Fingerprint`, and `AppKey.RemovedUnix`.
- [X] T010 [US1] Implement manifest parsing, field-specific preview errors, confirmation, and conversion-code exchange in `services/app/manifest.go`; follow `data-model.md` for `ManifestConversion.ExpiresUnix`, `ManifestConversion.ConsumedUnix`, `App.ClientSecretHash`, and `App.CredentialsIssuedUnix`.
- [X] T011 [US1] Add manifest conversion and app credential response types and handlers in `modules/structs/app.go` and `routers/api/v1/app/manifest.go`, then register them in `routers/api/v1/swagger/app.go`.
- [X] T012 [US1] Add owner app settings and key-management routes and templates in `routers/web/app/owner.go` and `templates/app/owner.tmpl`.
- [X] T013 [US1] Add manifest preview and confirmation interaction in `web_src/js/components/app/ManifestPreview.vue` and `templates/app/manifest.tmpl`.
- [X] T014 [US1] Add public app directory and details routes and templates in `routers/web/app/directory.go` and `templates/app/directory.tmpl`.
- [X] T015 [US1] Record app registration, changed fields, key creation/removal, and deletion in `services/audit/app.go`.

**Checkpoint**: An owner can independently create and manage an app, and visitors can browse public app details.

---

## Phase 4: User Story 2 - Install and control an app (Priority: P1)

**Goal**: Let account owners consent to app access, select repository coverage, and manage installations; let repository admins request installations.

**Independent Test**: Install a public app on a test organization with selected repositories, confirm displayed permissions and coverage, then suspend and uninstall it and verify no new access is granted.

### Tests for User Story 2

- [X] T016 [P] [US2] Cover all/selected coverage, owner-only lifecycle changes, repository requests, suspension, and uninstall in `tests/integration/app_installation_test.go`.
- [X] T017 [P] [US2] Cover permission review, repository selection, and installation controls in `tests/e2e/apps_installation.test.ts`.

### Implementation for User Story 2

- [X] T018 [US2] Implement install consent, public/private app eligibility, owner authorization, all/future versus selected repository coverage, coverage updates, suspension/resumption, and uninstall in `services/app/installation.go`; follow `data-model.md` for `App.Visibility`, `AppInstallation.AccountID`, `AppInstallation.InstalledByUserID`, `AppInstallation.RepositoryMode`, `AppInstallation.Status`, `AppInstallation.GrantedPermissions`, `InstallationRepository.InstallationID`, and `InstallationRepository.RepositoryID`.
- [X] T019 [US2] Implement repository-admin installation requests and owner notifications in `services/app/installation_request.go` and `services/uinotification/app.go`.
- [X] T020 [US2] Add installation review, repository picker, coverage display, and owner controls in `routers/web/app/installation.go`, `templates/app/install.tmpl`, and `web_src/js/components/app/RepositoryPicker.vue`.
- [X] T021 [US2] Record installation creation, repository changes, suspension, resumption, uninstall, and requests in `services/audit/app_installation.go`.

**Checkpoint**: An account owner can install and control repository access; repository requests alone never grant access.

---

## Phase 5: User Story 3 - Use the app’s identity and permissions (Priority: P1)

**Goal**: Authenticate apps, issue and revoke narrowed installation credentials, and enforce their limits across Gitea access surfaces.

**Independent Test**: Use an app credential against allowed and disallowed repositories and permission levels across supported surfaces; confirm expiry and app-bot attribution.

### Tests for User Story 3

- [X] T022 [P] [US3] Cover proof authentication, credential narrowing/expiry/revocation, and permission intersection in `tests/integration/app_credential_test.go`.
- [X] T023 [P] [US3] Cover app credential REST, Git-over-HTTP, LFS, and package-registry authorization in `tests/integration/app_access_surfaces_test.go`.

### Implementation for User Story 3

- [X] T024 [US3] Implement RS256 app proof authentication, active-key checks, ten-minute proof expiry, and app identity context in `services/auth/app_proof.go` and `models/user/app_actor.go`; follow `data-model.md` for `AppKey.KeyID`, `AppKey.PublicKey`, and `AppKey.RemovedUnix`.
- [X] T025 [US3] Implement installation credential issuance, repository/permission narrowing, one-hour maximum expiry, revocation, and immediate invalidation in `services/app/credential.go`; follow `data-model.md` for `InstallationCredential.TokenHash`, `InstallationCredential.TokenSalt`, `InstallationCredential.TokenLastEight`, `InstallationCredential.RepositoryIDs`, `InstallationCredential.Permissions`, `InstallationCredential.ExpiresUnix`, and `InstallationCredential.RevokedUnix`.
- [X] T026 [US3] Enforce the intersection of credential, installation, current app, and Gitea ACL permissions in `models/perm/access/app.go` for REST, Git-over-HTTP, LFS, and package-registry requests.
- [X] T027 [US3] Implement app installation-list, credential-issue, and credential-revoke API operations in `modules/structs/app_credential.go` and `routers/api/v1/app/installation.go`, and register their Swagger models in `routers/api/v1/swagger/app.go`.
- [X] T028 [US3] Integrate app bots with eligible branch-protection allowlists and status/check authorship in `models/perm/access/repo_permission.go` and `services/app/checks.go`; preserve bot sign-in denial and seat-exemption behavior.
- [X] T029 [US3] Record credential issuance scope and revocation without storing cleartext tokens in `services/audit/app_credential.go`.

**Checkpoint**: App credentials grant only currently approved access and can be revoked immediately.

---

## Phase 6: User Story 4 - Receive and manage app events (Priority: P2)

**Goal**: Deliver subscribed repository events and mandatory installation lifecycle events, and let owners inspect and redeliver outcomes.

**Independent Test**: Install an app on two accounts, trigger subscribed events in covered repositories, verify signed delivery payloads identify the installation, and inspect/redeliver a failed delivery.

### Tests for User Story 4

- [X] T030 [P] [US4] Cover subscription filtering, lifecycle delivery, HMAC signatures, delivery history, and redelivery in `tests/integration/app_event_delivery_test.go`.
- [X] T031 [P] [US4] Cover owner delivery history and redelivery controls in `tests/e2e/apps_deliveries.test.ts`.

### Implementation for User Story 4

- [X] T032 [P] [US4] Implement app webhook payload construction and HMAC-SHA-256 signatures with delivery/event headers in `services/webhook/app_signature.go`; follow `data-model.md` for `App.WebhookURL` and `App.WebhookSecretEncrypted`.
- [X] T033 [P] [US4] Revalidate webhook destinations under outbound request policy and bound delivery diagnostics in `modules/egress/app_webhook.go`.
- [X] T034 [US4] Implement event fan-out for push, create/delete, pull request/review, issue/comment, release, commit status, check run, repository, and member subscriptions; filter by active installation and repository coverage, always enqueue lifecycle events, and support queued outcomes/redelivery in `services/webhook/app_delivery.go` and `services/app/events.go`; follow `data-model.md` for `AppEventDelivery.AppID`, `AppEventDelivery.InstallationID`, `AppEventDelivery.Payload`, `AppEventDelivery.AttemptCount`, and `AppEventDelivery.ResponseBodyExcerpt`.
- [X] T035 [US4] Add recent delivery history and redelivery controls to app owner routes and templates in `routers/web/app/deliveries.go` and `templates/app/deliveries.tmpl`.

**Checkpoint**: Active installations receive only eligible events, with inspectable outcomes and owner-managed redelivery.

---

## Phase 7: User Story 5 - Authorize an app to act for a user (Priority: P2)

**Goal**: Let users authorize an app through OAuth and limit resulting access to the user's readable repositories covered by app installations.

**Independent Test**: Authorize an app as a user with mixed repository access, verify access only to the user-readable/installed overlap, create supported content, and confirm user-plus-app attribution.

### Tests for User Story 5

- [X] T036 [P] [US5] Cover OAuth consent, token refresh/revocation, repository intersection, and user/app content attribution in `tests/integration/app_user_authorization_test.go`.
- [X] T037 [P] [US5] Cover app authorization through the standard sign-in flow in `tests/e2e/apps_user_authorization.test.ts`.

### Implementation for User Story 5

- [X] T038 [P] [US5] Extend OAuth authorization-code and refresh handling for app clients, exact callbacks, required PKCE, confidential client authentication, and configured access/refresh lifetimes in `routers/web/auth/oauth2_provider.go` and `services/oauth2_provider/app.go`; follow `data-model.md` for `UserAuthorization.AppID`, `UserAuthorization.UserID`, and `UserAuthorization.RevokedUnix`.
- [X] T039 [P] [US5] Store app user access and refresh credentials as separately hashed, revocable records and invalidate both when authorization is revoked in `models/app/user_credential.go`; follow `data-model.md` for `UserAuthorization.RevokedUnix` and its explicit credential storage, expiry, and revocation rules.
- [X] T040 [US5] Enforce user-readable repository intersection with active app installation coverage and installation permissions in `models/perm/access/app_user.go`.
- [X] T041 [US5] Apply user-plus-app attribution to commits, issues, comments, releases, and reviews created through app authorization in `models/user/app_actor.go` and `services/app/attribution.go`.

**Checkpoint**: User-authorized actions respect both user access and installation scope, and retain clear attribution.

---

## Phase 8: User Story 6 - Govern apps across the instance (Priority: P2)

**Goal**: Let site administrators control app availability and limits, suspend apps, and review app activity.

**Independent Test**: Change feature and registration policies, verify registration/use follows them, suspend an app globally, and confirm new credentials and deliveries stop.

### Tests for User Story 6

- [X] T042 [P] [US6] Cover policy defaults/updates, owner limits, global disablement, app suspension, and audit history in `tests/integration/app_admin_test.go`.
- [X] T043 [P] [US6] Cover site app policy controls and app suspension in `tests/e2e/apps_admin.test.ts`.

### Implementation for User Story 6

- [X] T044 [US6] Add site Apps policy controls for feature enablement, registration, owner limits, logo size, and credential lifetimes in `routers/web/admin/apps.go` and `templates/admin/apps.tmpl`; resolve `InstanceAppPolicy.AppsEnabled`, `InstanceAppPolicy.UserRegistrationEnabled`, `InstanceAppPolicy.MaxAppsPerOwner`, `InstanceAppPolicy.LogoMaxBytes`, `InstanceAppPolicy.InstallationCredentialLifetime`, and `InstanceAppPolicy.UserAccessCredentialLifetime` from `data-model.md`.
- [X] T045 [US6] Implement instance-wide app suspension/restoration and enforce disabled/suspended policy during authentication and event dispatch in `services/app/admin.go`; follow `data-model.md` for `App.SuspendedAt`, `App.DeletedAt`, `AppInstallation.Status`, and `InstanceAppPolicy.AppsEnabled`.
- [X] T046 [US6] Add administrator app and installation activity views in `routers/web/admin/app_activity.go` and `templates/admin/app_activity.tmpl`.
- [X] T047 [US6] Record administrator policy changes and app suspension/restoration in `services/audit/app_admin.go`.

**Checkpoint**: Administrators can apply live instance policy, stop a misused app, and review its activity.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Validate shared lifecycle behavior and finish migration/API integration.

- [X] T048 [P] Verify app migration creation and rollback behavior in `modelmigration/v29/v370_test.go`.
- [X] T049 [P] Add Swagger coverage for app proof, installation credential, and conversion error responses in `routers/api/v1/swagger/app.go`.
- [X] T050 Verify shared app authorization across REST, Git-over-HTTP, LFS, and package-registry paths in `tests/integration/app_access_surfaces_test.go`.
- [X] T051 Validate the complete registration, installation, credential, user authorization, event, and administration scenarios from `specs/001-gitea-apps/quickstart.md` in `tests/e2e/apps.test.ts`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup and blocks all user stories.
- **User Stories (Phases 3–8)**: Start after the foundation. US1 and US2 can be developed in parallel using seeded app data; US3, US4, and US5 need app and installation records from US1/US2, and US6 can proceed alongside them.
- **Polish (Phase 9)**: Depends on the stories being validated and API/schema work being integrated.

### User Story Dependencies

- **US1 (P1)**: Depends on the foundation; no other story dependency.
- **US2 (P1)**: Depends on the foundation and app records; can use seeded app data while US1's UI and registration flow are developed.
- **US3 (P1)**: Depends on app keys from US1 and installations from US2.
- **US4 (P2)**: Depends on app webhook settings from US1 and installations from US2.
- **US5 (P2)**: Depends on app callbacks from US1 and installations from US2.
- **US6 (P2)**: Depends on shared policy foundation; its admin controls can proceed in parallel with other stories.

### Parallel Opportunities

- The installation/credential models, authorization/delivery models, and runtime policy accessors can proceed in parallel after the App/AppKey types; the migration follows all model definitions.
- Within US1, the integration and browser registration tests can proceed in parallel; service tasks follow the shared persistence records and their service dependencies.
- Within US2, request notification work can proceed alongside the installation page after the installation service contract is defined.
- Within US3, app proof authentication and the shared permission adapter can proceed in parallel after persistence types; API handlers follow both.
- Within US4, signature construction and outbound destination policy can proceed in parallel; event fan-out follows them, and owner views follow delivery behavior.
- Within US5, OAuth route handling and credential storage can proceed in parallel after the shared authorization records exist; intersection and attribution integrate afterward.
- US1 and US2 can start in parallel after foundation; US6 can be developed in parallel with US3–US5.

## Parallel Examples by User Story

The paired test tasks in each story use separate files and can be written/run together before that story's implementation.

```text
User Story 1: T006 registration integration coverage; T007 registration/manifest browser flow
User Story 2: T016 installation integration coverage; T017 installation browser flow
User Story 3: T022 credential integration coverage; T023 access-surface integration coverage
User Story 4: T030 event-delivery integration coverage; T031 delivery-history browser flow
User Story 5: T036 authorization integration coverage; T037 OAuth browser flow
User Story 6: T042 administration integration coverage; T043 administration browser flow
```

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Setup and Foundational phases.
2. Complete User Story 1 and validate owner registration, settings, key handling, manifest exchange, and public directory independently.
3. Stop at the US1 checkpoint for an initial demo; add installation and scoped-access stories to deliver an operational app integration.

### Incremental Delivery

1. Complete Setup and Foundational phases.
2. Deliver US1 registration and app identity.
3. Deliver US2 installation consent and repository coverage.
4. Deliver US3 scoped app credentials, then US4 events and US5 user authorization.
5. Deliver US6 instance governance and finish cross-cutting validation.

## Notes

- Every task uses the required checkbox, sequential ID, applicable parallel/story labels, and at least one explicit file path.
- Tasks that implement constrained data-model fields cite `data-model.md` and the exact entity fields they resolve.
- Test tasks are story-scoped and precede that story's implementation tasks.
