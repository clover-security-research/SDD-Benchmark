---
description: "Task list for Gitea Apps"
---

# Tasks: Gitea Apps

**Input**: Design documents from `/specs/001-gitea-apps/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/apps-api.yaml`, `quickstart.md`

**Tests**: Focused unit, integration, and e2e coverage is included as called for by the feature's independent test scenarios and the automated validation commands in `quickstart.md`.

**Organization**: Tasks are grouped by user story to support incremental implementation and validation.

## Phase 1: Setup

**Purpose**: Add the shared Apps configuration required by the feature.

- [ ] T001 Add typed Apps settings and document their enabled defaults, per-owner app limit, and installation token lifetime in `modules/setting/app.go`, `modules/setting/setting.go`, and `custom/conf/app.example.ini`

---

## Phase 2: Foundational

**Purpose**: Establish persistent model registration and the shared authorization context required by the app stories.

- [ ] T002 Register the `models/app` XORM models and append their schema migration in `models/app/models.go`, `modelmigration/migrations.go`, and `modelmigration/v29/v370.go`
- [ ] T003 Define the app permission categories and operation mapping in `services/app/permissions.go`, then attach app credential context to request identities in `models/user/user_extdata.go` and `services/auth/app.go`

**Checkpoint**: Shared configuration, persistence, and request context are available before story work begins.

---

## Phase 3: User Story 1 - Register an app identity (Priority: P1) 🎯 MVP

**Goal**: Let a user or organization owner register and manage an app with its own non-login bot identity and one-time-disclosed keys.

**Independent Test**: Register an app under a user and an organization, confirm owner-only management and a non-login, non-billable bot, then create two keys and verify a third is refused and private key material is not shown again.

### Tests for User Story 1

- [ ] T004 [P] [US1] Add registration and key lifecycle unit coverage in `services/app/app_test.go` for owner validation, per-owner limits, slug uniqueness, key limits, and one-time key disclosure
- [ ] T005 [P] [US1] Add registration, bot identity, and owner access integration coverage in `tests/integration/app_registration_test.go`
- [ ] T006 [US1] Add the registration and key-management browser journey in `tests/e2e/apps.test.e2e.ts`

### Implementation for User Story 1

- [ ] T007 [US1] Define App persistence and validation in `models/app/app.go`; cite `data-model.md` constraints for `App.slug`, `App.client_id`, `App.owner_user_id`, `App.owner_account_type`, `App.visibility`, `App.permission_set`, `App.callback_uris`, and `App.lifecycle_state`
- [ ] T008 [US1] Define AppKey persistence and public fingerprint handling in `models/app/key.go`; cite `data-model.md` constraints for `AppKey.app_id`, `AppKey.fingerprint`, `AppKey.revoked_at`, and the one-time, unstored private key
- [ ] T009 [US1] Create persistent non-login bot users for apps and preserve identity on app removal in `services/app/bot.go` and `models/user/user.go`
- [ ] T010 [US1] Implement app registration, organization ownership checks, transactional per-owner limits, and unique slug allocation in `services/app/registration.go`; cite `data-model.md` constraints for `App.owner_user_id` and the per-owner app maximum
- [ ] T011 [US1] Implement key generation, fingerprint display, two-active-key enforcement, revocation, and immediate auth rejection in `services/app/keys.go`; cite `data-model.md` constraints for `AppKey.fingerprint`, `AppKey.revoked_at`, and private-key non-persistence
- [ ] T012 [US1] Add app creation, detail editing, and key management handlers in `routers/web/app/owner.go` and register them in `routers/web/web.go`
- [ ] T013 [US1] Add app owner creation, settings, and key fingerprint templates in `templates/app/owner_create.tmpl`, `templates/app/owner_settings.tmpl`, and `templates/app/keys.tmpl`
- [ ] T014 [US1] Add audit records for app creation, updates, deletion, and key changes in `services/audit/app.go` and `models/audit/action.go`
- [ ] T015 [P] [US1] Add user-facing registration, validation, and key disclosure strings in `options/locale/locale_en-US.json`

**Checkpoint**: User-owned and organization-owned app registration works independently, including key lifecycle and bot identity.

---

## Phase 4: User Story 2 - Create an app from a manifest (Priority: P1)

**Goal**: Allow a developer to review a manifest, confirm creation, and exchange a short-lived single-use code for initial credentials.

**Independent Test**: Preview a valid manifest without creating an app, confirm it, exchange the callback code once, then verify a second or expired exchange returns no credentials; invalid fields and logo responses identify the affected field and response details.

### Tests for User Story 2

- [ ] T016 [P] [US2] Add manifest parsing, logo bounds, and exchange code unit coverage in `services/app/manifest_test.go`
- [ ] T017 [US2] Add manifest preview, confirmation, callback, and one-time exchange integration coverage in `tests/integration/app_manifest_test.go`
- [ ] T018 [US2] Add the manifest preview and confirmation browser journey in `tests/e2e/apps.test.e2e.ts`

### Implementation for User Story 2

- [ ] T019 [US2] Define single-use manifest exchange persistence in `models/app/manifest_exchange.go`; cite `data-model.md` constraints for `ManifestExchange.code_hash`, `ManifestExchange.callback_uri`, `ManifestExchange.expires_at`, `ManifestExchange.consumed_at`, `ManifestExchange.temporary_private_key_payload`, and atomic consumption
- [ ] T020 [US2] Parse and validate manifest fields and retrieve logos with the redirect, size, timeout, content-type, egress, and bounded-error rules in `services/app/manifest.go`
- [ ] T021 [US2] Implement manifest preview and confirmed app/key creation using the registration service in `services/app/manifest_flow.go`
- [ ] T022 [US2] Implement atomic code creation and one-time credential exchange in `services/app/manifest_exchange.go`
- [ ] T023 [US2] Add manifest preview and confirmation handlers in `routers/web/app/manifest.go` and register them in `routers/web/web.go`
- [ ] T024 [US2] Add manifest review and field-level error templates in `templates/app/manifest_review.tmpl` and `templates/app/manifest_error.tmpl`
- [ ] T025 [US2] Implement the manifest exchange response contract in `modules/structs/app.go`, `routers/api/v1/app/manifest.go`, and `routers/api/v1/api.go`; cite `contracts/apps-api.yaml` path `/apps/manifest/exchange`
- [ ] T026 [P] [US2] Add manifest review and logo retrieval error strings in `options/locale/locale_en-US.json`

**Checkpoint**: Manifest creation requires explicit review and the initial private key is returned only through one successful exchange.

---

## Phase 5: User Story 3 - Install an app with reviewed access (Priority: P1)

**Goal**: Let eligible users review requested permissions and events, select repositories, install apps, and let repository administrators request installation.

**Independent Test**: Install a public app on selected repositories and verify an unselected repository is excluded; confirm all-repository mode includes later repositories, private-app ownership rules hold, and a pending request grants no access.

### Tests for User Story 3

- [ ] T027 [P] [US3] Add installation and repository selection unit coverage in `services/app/installation_test.go`
- [ ] T028 [US3] Add installation review, access selection, and request workflow integration coverage in `tests/integration/app_installation_test.go`
- [ ] T029 [US3] Add the owner installation review and selection browser journey in `tests/e2e/apps.test.e2e.ts`

### Implementation for User Story 3

- [ ] T030 [US3] Define Installation, selected repository, and installation request persistence in `models/app/installation.go`, `models/app/installation_repository.go`, and `models/app/installation_request.go`; cite `data-model.md` constraints for `Installation.app_id`, `Installation.account_user_id`, `Installation.installer_user_id`, `Installation.repository_selection`, `Installation.granted_permissions`, `Installation.status`, `InstallationRepository.installation_id`, `InstallationRepository.repository_id`, `InstallationRequest.status`, and `InstallationRequest.resolved_by_user_id`
- [ ] T031 [US3] Implement public/private app eligibility, owner authorization, all/selected repository resolution, and pending request rules in `services/app/installation.go`; cite `data-model.md` constraints for `Installation.account_user_id`, `Installation.repository_selection`, `InstallationRepository.repository_id`, and `InstallationRequest.status`
- [ ] T032 [US3] Add the public app directory and permission/event installation review handlers in `routers/web/app/directory.go` and `routers/web/app/install.go`
- [ ] T033 [US3] Add public directory, permission/event review, repository selection, and installation detail templates in `templates/app/directory.tmpl`, `templates/app/install_review.tmpl`, and `templates/app/installation.tmpl`
- [ ] T034 [US3] Implement repository administrator app requests, owner resolution actions, and request notifications in `services/app/installation_request.go` and `routers/web/app/requests.go`
- [ ] T035 [US3] Show apps covering a repository and allow repository administrators to request installation from repository settings in `routers/web/repo/settings/app.go` and `templates/repo/settings/app.tmpl`
- [ ] T036 [US3] Add installation audit actions and user-facing app install/request strings in `services/audit/app.go`, `models/audit/action.go`, and `options/locale/locale_en-US.json`

**Checkpoint**: App installation review, repository coverage, visibility rules, and owner-mediated requests work without granting access prematurely.

---

## Phase 6: User Story 4 - Use short-lived app access (Priority: P1)

**Goal**: Authenticate apps with registered keys, issue revocable installation credentials, and enforce repository and permission grants on supported operations.

**Independent Test**: Authenticate an app, list only its installations, issue a narrowed credential, verify permitted operations succeed only within granted repositories and permissions, and verify overbroad requests, revoked credentials, and credentials for suspended installations fail.

### Tests for User Story 4

- [ ] T037 [P] [US4] Add app JWT, grant narrowing, expiry, revocation, and suspension unit coverage in `services/app/credential_test.go`
- [ ] T038 [US4] Add API credential and repository/permission enforcement integration coverage in `tests/integration/app_access_test.go`
- [ ] T039 [US4] Add selected-versus-unselected repository access browser/API journey in `tests/e2e/apps.test.e2e.ts`

### Implementation for User Story 4

- [ ] T040 [US4] Define immutable credential and repository grant snapshot persistence in `models/app/credential.go` and `models/app/credential_repository.go`; cite `data-model.md` constraints for `AppAccessCredential.app_id`, `AppAccessCredential.installation_id`, `AppAccessCredential.token_hash`, `AppAccessCredential.expires_at`, `AppAccessCredential.revoked_at`, `AppAccessCredential.permission_snapshot`, `AppAccessCredentialRepository.credential_id`, and `AppAccessCredentialRepository.repository_id`
- [ ] T041 [US4] Implement app JWT verification, active key lookup, installation listing, narrowed credential issuance, credential revocation, and lifecycle checks in `services/app/credential.go`; cite `data-model.md` constraints for `AppAccessCredential.expires_at`, `AppAccessCredential.permission_snapshot`, `AppAccessCredentialRepository.credential_id`, and `AppAccessCredentialRepository.repository_id`
- [ ] T042 [US4] Implement app installation list, credential issue, and revoke request/response structs and handlers in `modules/structs/app.go`, `routers/api/v1/app/installations.go`, and `routers/api/v1/api.go`; cite `contracts/apps-api.yaml` paths `/app/installations` and `/app/installations/{installation_id}/access_tokens`
- [ ] T043 [US4] Add repository listing for an authenticated installation credential in `routers/api/v1/app/repositories.go` and register `/installation/repositories` in `routers/api/v1/api.go`; cite `contracts/apps-api.yaml` path `/installation/repositories`
- [ ] T044 [US4] Enforce app permission categories and repository coverage in shared repository access checks in `models/perm/access/access.go` and `services/auth/app.go`
- [ ] T045 [US4] Enforce app credential policy for Git HTTP and large-file operations in `routers/common/lfs.go` and `services/lfs/server.go`
- [ ] T046 [US4] Enforce app credential policy for package operations in `routers/web/shared/packages/packages.go` and `models/packages/package.go`
- [ ] T047 [US4] Add permission and repository-scope checks for repository API operations in `routers/api/v1/repo/repo.go`, `routers/api/v1/repo/file.go`, and `routers/api/v1/repo/issue.go`
- [ ] T048 [US4] Add installation credential creation and revocation audit details in `services/audit/app.go` and `models/audit/action.go`

**Checkpoint**: Installation credentials are scoped, short-lived, revocable, and enforced across supported repository, Git/LFS, and package access paths.

---

## Phase 7: User Story 6 - Manage app events and stop access (Priority: P1)

**Goal**: Let app owners manage event subscriptions and delivery history, while installation and site owners can suspend, restore, or remove access.

**Independent Test**: Trigger a subscribed and a lifecycle event, inspect the signed delivery and history, retry a failed delivery, then suspend one installation and verify its later requests and deliveries stop while another installation remains active.

### Tests for User Story 6

- [ ] T049 [P] [US6] Add event subscription, delivery state, signature, retry, and suspension unit coverage in `services/app/delivery_test.go`
- [ ] T050 [US6] Add webhook delivery, lifecycle, notification, and admin suspension integration coverage in `tests/integration/app_delivery_test.go`
- [ ] T051 [US6] Add delivery history, retry, suspend, and restore browser coverage in `tests/e2e/apps.test.e2e.ts`

### Implementation for User Story 6

- [ ] T052 [US6] Define app delivery persistence and history fields in `models/app/delivery.go`; cite `data-model.md` constraints for `AppDelivery.event_type`, `AppDelivery.installation_id`, `AppDelivery.status`, `AppDelivery.attempt_count`, `AppDelivery.event_id`, and suspended-delivery checks
- [ ] T053 [US6] Fan out subscribed events and mandatory lifecycle events to installation-scoped queued deliveries in `services/webhook/app.go` and `services/app/delivery.go`; cite `data-model.md` constraints for `AppDelivery.event_type`, `AppDelivery.installation_id`, and `AppDelivery.event_id`
- [ ] T054 [US6] Implement signed delivery attempts, persisted response history, suspension checks before send, and redelivery with the saved payload identity in `services/app/delivery.go`; cite `data-model.md` constraints for `AppDelivery.status`, `AppDelivery.attempt_count`, and `AppDelivery.event_id`
- [ ] T055 [US6] Implement app webhook/event settings, delivery history, retry, and installation lifecycle handlers in `routers/web/app/deliveries.go`, `routers/web/app/settings.go`, and `routers/web/app/install.go`
- [ ] T056 [US6] Add owner delivery history, webhook settings, installation suspend/restore/remove, and site-admin app controls in `templates/app/deliveries.tmpl`, `templates/app/webhook_settings.tmpl`, `templates/app/installation.tmpl`, and `templates/admin/apps.tmpl`
- [ ] T057 [US6] Notify installation owners about app permission and event changes and show changed grant details in `services/app/notifications.go` and `templates/app/installation.tmpl`
- [ ] T058 [US6] Add lifecycle audit records and event delivery, suspension, and notification strings in `services/audit/app.go`, `models/audit/action.go`, and `options/locale/locale_en-US.json`

**Checkpoint**: Owners can inspect and retry app deliveries, while installation-level and instance-wide suspension stop access and event sends at the correct scope.

---

## Phase 8: User Story 5 - Authorize an app to act for a user (Priority: P2)

**Goal**: Reuse Gitea's OAuth consent and refresh flow while limiting app-on-behalf-of-user access to the intersection of user access and active installation grants.

**Independent Test**: Authorize an app, perform a supported operation on a repository readable by the user and covered by an installation, verify attribution identifies both user and app, and verify repositories outside the overlap or refresh period are denied.

### Tests for User Story 5

- [ ] T059 [P] [US5] Add user authorization lifetime, revocation, and repository intersection unit coverage in `services/app/user_authorization_test.go`
- [ ] T060 [US5] Add OAuth authorization and app attribution integration coverage in `tests/integration/app_user_authorization_test.go`
- [ ] T061 [US5] Add user consent, authorized operation, and attribution browser coverage in `tests/e2e/apps.test.e2e.ts`

### Implementation for User Story 5

- [ ] T062 [US5] Define app-user authorization records and lifecycle in `models/app/user_authorization.go`; cite `data-model.md` constraints for `AppUserAuthorization.app_id`, `AppUserAuthorization.user_id`, `AppUserAuthorization.revoked_at`, the active grant uniqueness rule, and eight-hour/30-day token limits
- [ ] T063 [US5] Integrate app association, exact registered callback validation, eight-hour access tokens, and 30-day refresh limits with the OAuth provider in `services/oauth2_provider/app.go` and `services/app/user_authorization.go`; cite `data-model.md` constraints for `AppUserAuthorization.app_id`, `AppUserAuthorization.user_id`, and callback matching
- [ ] T064 [US5] Enforce repository and permission intersection for user-authorized app requests in `services/auth/app_user.go` and `models/perm/access/access.go`; cite `data-model.md` constraints for `AppUserAuthorization` access intersection
- [ ] T065 [US5] Add the app consent and authorization management screens using the existing OAuth flow in `routers/web/auth/app.go`, `templates/app/authorize.tmpl`, and `routers/web/web.go`
- [ ] T066 [US5] Attribute app-mediated content to the user and expose app identity in activity views in `models/user/user_extdata.go` and `templates/user/dashboard/feeds.tmpl`

**Checkpoint**: User-authorized access stays within user and installation grants, and app-mediated activity retains user attribution with app identification.

---

## Phase 9: User Story 7 - Use bot identities in repository protections (Priority: P2)

**Goal**: Use installed app bots in repository protection allowlists and publish permission-controlled check runs that can be required by repository rules.

**Independent Test**: Add an eligible app bot to a protection rule, verify the configured action is allowed, publish a check with check-write permission and require it, then verify an app without that permission is denied.

### Tests for User Story 7

- [ ] T067 [P] [US7] Add check run validation, update ownership, and required-check eligibility unit coverage in `models/app/check_run_test.go`
- [ ] T068 [US7] Add check API, permission, and branch protection integration coverage in `tests/integration/app_check_run_test.go`
- [ ] T069 [US7] Add bot allowlist and required-check browser coverage in `tests/e2e/apps.test.e2e.ts`

### Implementation for User Story 7

- [ ] T070 [US7] Define check-run persistence and status lifecycle validation in `models/app/check_run.go`; cite `data-model.md` constraints for `CheckRun.repository_id`, `CheckRun.commit_sha`, `CheckRun.app_id`, `CheckRun.status`, `CheckRun.conclusion`, `CheckRun.name`, and same-app update ownership
- [ ] T071 [US7] Implement check run create, read, and update services with repository and check-write permission enforcement in `services/app/check_run.go`; cite `data-model.md` constraints for `CheckRun.app_id`, `CheckRun.repository_id`, and valid status transitions
- [ ] T072 [US7] Implement check run API structs and routes from the contract in `modules/structs/app.go`, `routers/api/v1/repo/check_run.go`, and `routers/api/v1/api.go`; cite `contracts/apps-api.yaml` paths `/repos/{owner}/{repo}/check-runs` and `/repos/{owner}/{repo}/check-runs/{check_run_id}`
- [ ] T073 [US7] Add installed app bot eligibility to branch protection allowlists in `models/git/protected_branch.go` and `routers/web/repo/settings/branches.go`
- [ ] T074 [US7] Expose eligible successful check names to required status selection and enforcement in `models/app/check_run.go`, `models/git/protected_branch.go`, and `templates/repo/settings/branches.tmpl`
- [ ] T075 [US7] Add check run and branch protection permission strings in `options/locale/locale_en-US.json`

**Checkpoint**: App bots can be selected for repository protection rules and only authorized apps can publish eligible checks.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Confirm generated API documentation, configuration documentation, and validation guidance match the implementation.

- [ ] T076 [P] Update app API annotations in `routers/api/v1/swagger/app.go` and regenerate the Swagger 2.0 and OpenAPI specifications with `make generate-swagger`
- [ ] T077 [P] Complete Apps configuration guidance in `custom/conf/app.example.ini` and `docs/development.md`
- [ ] T078 Run the cross-database migration validation workflow for `modelmigration/v29/v370.go` and the model migration test configuration
- [ ] T079 Run the focused automated validation commands documented in `specs/001-gitea-apps/quickstart.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; settings establish the instance-wide controls.
- **Foundational (Phase 2)**: Depends on Phase 1 and blocks all user stories because the model registry, migration, and shared credential context are common prerequisites.
- **User Stories (Phases 3–9)**: Depend on Phase 2 and follow the dependencies below. Tasks within a story follow the order shown, with tests preceding implementation.
- **Polish (Phase 10)**: Depends on all selected stories being complete.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2; establishes app registration, keys, bot identity, and owner management.
- **User Story 2 (P1)**: Depends on User Story 1 registration and key services for confirmed manifest creation.
- **User Story 3 (P1)**: Depends on User Story 1 app records and owner/visibility rules.
- **User Story 4 (P1)**: Depends on User Stories 1 and 3 for app keys, bot identity, installations, and repository grants.
- **User Story 6 (P1)**: Depends on User Stories 1 and 3 for app event configuration and installations; suspension enforcement also uses User Story 4's credential context.
- **User Story 5 (P2)**: Depends on User Stories 3 and 4 for active installation coverage and shared access enforcement.
- **User Story 7 (P2)**: Depends on User Stories 1 and 4 for bot identity and app credential context; check runs additionally use installed repository access.

### Within Each User Story

- Add focused tests before implementation tasks.
- Implement models and validation before services, routes, and UI.
- Use the independent test criterion at each story checkpoint before starting dependent stories.

### Parallel Opportunities

- T004 and T005 can run in parallel; T015 is isolated locale work after the registration strings are known.
- T016 can run alongside T017; T026 is isolated locale work.
- T027 can run alongside T028; T036 audit/locale work can be done independently of the directory templates after the service events are defined.
- T037 can run alongside T038; API contract routes in T042/T043 are separate from the shared API, Git/LFS, and package enforcement tasks T044–T047 once credential context is defined.
- T049 and T050 can run in parallel; delivery UI in T056 can proceed separately from the notification service in T057.
- T059 can run alongside T060; T065 and T066 touch separate OAuth UI and attribution paths.
- T067 and T068 can run in parallel; T073 branch allowlists can proceed independently from check API tasks after bot identity exists.
- T076 and T077 are independent documentation/generated-output tasks.

## Parallel Example: User Story 1

```text
Task: T004 registration and key lifecycle unit coverage in services/app/app_test.go
Task: T005 registration, bot identity, and owner access integration coverage in tests/integration/app_registration_test.go
```

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3, User Story 1.
3. Validate registration, ownership, bot identity, and key lifecycle independently.
4. Continue with manifest creation and installation as the next P1 increments.

### Incremental Delivery

1. Complete setup and foundation.
2. Deliver User Story 1 registration and app identity.
3. Add User Story 2 manifest setup and User Story 3 reviewed installation.
4. Add User Story 4 scoped credentials and User Story 6 delivery and lifecycle controls.
5. Add User Story 5 delegated user access and User Story 7 branch protections and checks.
6. Run the cross-database migration and focused validation workflow.

### Parallel Team Strategy

After foundational work and User Story 1 are complete, separate contributors can take manifest setup (US2) and installation review (US3). US4 and US6 follow installation completion; US5 and US7 follow the shared credential and installation paths they extend.
