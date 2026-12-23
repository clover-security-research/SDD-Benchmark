---

description: "Task list for Directory Sync implementation"
---

# Tasks: Directory Sync (SCIM 2.0 Provisioning)

**Input**: Design documents from `/specs/001-directory-sync/`

**Prerequisites**: `plan.md`, `spec.md`; supporting details in `research.md`, `data-model.md`, `contracts/`, and `quickstart.md`.

**Tests**: No test tasks are included because the feature specification does not explicitly request test-first work. Each user story has independent validation criteria below; implementation should follow the repository's collocated Vitest conventions.

**Organization**: Tasks are grouped by user story to enable independent implementation and delivery.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because they touch separate files and have no unfinished dependencies.
- **[Story]**: User story associated with this task.
- Paths are repository-relative and point to the planned implementation locations.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add route entry points for the external SCIM surface and authenticated management RPC surface.

- [X] T001 Register the `/scim/v2` router outside Outline's session RPC middleware in `server/routes/index.ts` and register the `directorySync` RPC route namespace in `server/routes/api/index.ts`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish the connection record, token authentication, and shared SCIM protocol utilities required by provisioning, settings, and diagnostics.

- [X] T002 Add `DirectoryConnection` model registration and its migration in `server/models/DirectoryConnection.ts`, `server/models/index.ts`, and `server/migrations/`; implement the canonical fields and constraints from `data-model.md` for `DirectoryConnection.teamId`, `DirectoryConnection.provider`, `DirectoryConnection.enabled`, `DirectoryConnection.defaultRole`, `DirectoryConnection.currentTokenHash`, `DirectoryConnection.previousTokenHash`, `DirectoryConnection.previousTokenExpiresAt`, `DirectoryConnection.tokenLastRotatedAt`, and `DirectoryConnection.lastRequestAt`.
- [X] T003 [P] Add shared provider, SCIM resource, and Directory Sync DTO definitions in `shared/types/DirectorySync.ts` and export them from `shared/types/index.ts`; constrain provider and role values to the choices in `data-model.md` `DirectoryConnection.provider`, `DirectoryConnection.defaultRole`, and `DirectoryUser.explicitRole`.
- [X] T004 Implement SCIM bearer-token lookup, current/one-hour-predecessor validation, enabled-connection enforcement, and workspace scoping in `server/routes/scim/middlewares/authentication.ts`, using only stored hashes and resolving the connection before any tenant resource lookup.
- [X] T005 [P] Implement reusable SCIM error responses, request parsing, supported equality-filter parsing, pagination, attribute projection, and bounded request/page validation in `server/utils/scim/ScimHelper.ts` and `server/utils/scim/ScimFilter.ts`; reject unsupported filters before any mutation.
- [X] T006 Add cloud entitlement/rollout and self-hosted configuration checks for Directory Sync in `server/policies/utils.ts` and `server/policies/team.ts`, so both management operations and SCIM authentication enforce feature availability server-side.

**Checkpoint**: The route surfaces, connection persistence, tenant token boundary, shared SCIM behavior, and feature gate are available for story implementation.

---

## Phase 3: User Story 1 - Provision and offboard people (Priority: P1) 🎯 MVP

**Goal**: Provision, link, update, suspend, reactivate, and safely hand over directory-managed users while preserving their account content.

**Independent Test**: With an enabled test connection, create and link users through SCIM, exercise profile replacement and patch, deactivate/delete and reactivate users, then verify account uniqueness, profile state, interactive access revocation, retained content, and the 14-day integration handover behavior.

### Implementation for User Story 1

- [X] T007 [P] [US1] Add `DirectoryUser` model and migration in `server/models/DirectoryUser.ts`, `server/models/index.ts`, and `server/migrations/`; implement `data-model.md` constraints for `DirectoryUser.connectionId`, `DirectoryUser.userId`, `DirectoryUser.externalId`, `DirectoryUser.directoryActive`, and `DirectoryUser.explicitRole`, including connection-scoped uniqueness and the allowed role values.
- [X] T008 [US1] Add nullable `User.title` storage as specified in `data-model.md` Existing Model Integration for `User.title`, and include title in user update and presenter paths in `server/models/User.ts`, `server/presenters/UserPresenter.ts`, and `server/migrations/`; keep profile writes on the existing user update and avatar flows.
- [X] T009 [P] [US1] Implement SCIM User input normalization and validation in `server/utils/scim/ScimUser.ts`; require normalized `userName` and primary email equivalence as specified for `DirectoryUser.userName` and `DirectoryUser.primaryEmail` in `data-model.md`, apply existing Outline email validation, accept documented string booleans and omitted email types, ignore password values, and validate explicit roles before writes according to `data-model.md` `DirectoryUser.externalId` and `DirectoryUser.explicitRole`.
- [X] T010 [US1] Implement transactional user create/link/update and identity resolution in `server/commands/directorySync/userProvisioner.ts`; match connection-scoped external ID then case-insensitive email, prevent concurrent duplicate account creation, reject conflicting identities atomically, and use normal user lifecycle hooks. Apply the matching and transaction rules in `data-model.md` `DirectoryUser.connectionId`, `DirectoryUser.userId`, `DirectoryUser.externalId`, and `DirectoryUser.directoryActive`.
- [X] T011 [US1] Implement SCIM User create, read, list, replace, PATCH, and DELETE handlers in `server/routes/scim/users.ts`; support the filters and projection from `contracts/scim-v2.openapi.yaml`, validate every PATCH operation before applying any, preserve password-ignore and full-replacement provider variants, and return SCIM errors without partial mutation.
- [X] T012 [US1] Implement authenticated SCIM discovery handlers for `/ServiceProviderConfig`, `/Schemas`, and `/ResourceTypes` in `server/routes/scim/discovery.ts`, and mount them through `server/routes/scim/index.ts` with the bearer middleware from T004.
- [X] T013 [P] [US1] Add `CredentialHandover` model and migration in `server/models/CredentialHandover.ts`, `server/models/index.ts`, and `server/migrations/`; implement `data-model.md` rules for `CredentialHandover.userId`, `CredentialHandover.credentialType`, `CredentialHandover.credentialId`, `CredentialHandover.startedAt`, `CredentialHandover.endsAt`, `CredentialHandover.reassignedToId`, and `CredentialHandover.completedAt`, including the 14-day deadline and pending-record uniqueness.
- [X] T014 [US1] Integrate deactivation with handover record creation and schedule expiry work after commit in `server/commands/directorySync/userProvisioner.ts`, `server/queues/tasks/ExpireCredentialHandoverTask.ts`, and `server/queues/tasks/base/CronTask.ts`; preserve user/content records and fail the whole mutation if it would remove the workspace's final active admin.
- [X] T015 [US1] Enforce handover deadlines for API-key and OAuth authorization authentication in `server/middlewares/authentication.ts`, `server/models/ApiKey.ts`, and `server/models/oauth/OAuthAuthentication.ts`; preserve interactive and collaboration revocation immediately while allowing eligible integrations only until reassignment or expiry.
- [X] T016 [US1] Add admin credential reassignment command and authenticated RPC operation in `server/commands/directorySync/credentialHandover.ts` and `server/routes/api/directorySync/credentialHandover.ts`; allow only eligible pending records to be reassigned and mark them complete in the same transaction.
- [X] T017 [US1] Add the daily pending-handover admin notice task and schedule it in `server/queues/tasks/DirectoryCredentialHandoverNotificationTask.ts` and `server/queues/tasks/base/CronTask.ts`; notify only while eligible records remain pending.

**Checkpoint**: User provisioning and offboarding work through the SCIM contract, preserve account content, and correctly enforce the integration handover interval.

---

## Phase 4: User Story 2 - Connect and manage a directory (Priority: P1)

**Goal**: Let workspace admins enable the feature and grant narrow manager access, and let admins or directory managers configure and rotate a supported IdP connection.

**Independent Test**: As an admin, enable the feature, grant/revoke a directory manager, and configure/rotate a provider token. As the manager, verify the SCIM address and one-time token display while confirming unrelated administrative actions remain forbidden; disable the connection and verify token access stops without changing provisioned account state.

### Implementation for User Story 2

- [X] T018 [P] [US2] Add `DirectoryManager` model and migration in `server/models/DirectoryManager.ts`, `server/models/index.ts`, and `server/migrations/`; implement `data-model.md` requirements for `DirectoryManager.teamId`, `DirectoryManager.userId`, and `DirectoryManager.grantedById`, including same-workspace membership and `(teamId, userId)` uniqueness.
- [X] T019 [US2] Add the narrow `manageDirectorySync` permission and enforce admin-only enable/disable and manager grants in `server/policies/team.ts` and `server/policies/utils.ts`; ensure revocation denies the next management request without changing the member's workspace role.
- [X] T020 [US2] Implement connection get/update, enable/disable, token rotation, and manager-grant commands in `server/commands/directorySync/connection.ts` and `server/commands/directorySync/manager.ts`; atomically clear both hashes on disable and return a new raw token only in its rotation response, with the prior hash accepted for one hour.
- [X] T021 [US2] Implement management RPC schemas and operations from `contracts/admin-api.md` in `server/routes/api/directorySync/index.ts`, `server/routes/api/directorySync/schema.ts`, and `server/routes/api/directorySync/connection.ts`; enforce feature gating, workspace scoping, provider/role validation, and post-commit scheduling when default-role or mapping configuration changes.
- [X] T022 [P] [US2] Build the Directory Sync settings connection and manager UI in `app/scenes/Settings/DirectorySync/Connection.tsx`, `app/scenes/Settings/DirectorySync/Managers.tsx`, and `app/scenes/Settings/DirectorySync/index.tsx`; support enabled state, supported providers, service address, one-time token copy/rotation, and admin-only manager grants.
- [X] T023 [US2] Add Directory Sync settings navigation, route access, and MobX store actions for the management RPC operations in `app/scenes/Settings/Settings.tsx`, `app/stores/DirectorySyncStore.ts`, and `app/scenes/Settings/DirectorySync/Connection.tsx`; hide unavailable features and show permission/entitlement errors from server responses.

**Checkpoint**: Admins can enable and delegate Directory Sync; managers can configure only Directory Sync and cannot retrieve a token after the one-time rotation response.

---

## Phase 5: User Story 3 - Apply directory groups and roles (Priority: P1)

**Goal**: Synchronize IdP groups and memberships, apply role precedence, and mark managed user settings as read-only.

**Independent Test**: Push a group and membership set, configure overlapping group mappings and a default role, then verify synchronized membership, explicit-role/highest-mapping/default precedence, managed-field badges, and rejection of invalid roles or manual managed-group edits.

### Implementation for User Story 3

- [X] T024 [P] [US3] Add `DirectoryGroup` and `DirectoryRoleMapping` models and migrations in `server/models/DirectoryGroup.ts`, `server/models/DirectoryRoleMapping.ts`, `server/models/index.ts`, and `server/migrations/`; implement `data-model.md` constraints for `DirectoryGroup.connectionId`, `DirectoryGroup.groupId`, `DirectoryGroup.externalId`, `Group.name`, `DirectoryRoleMapping.connectionId`, `DirectoryRoleMapping.externalGroupId`, and `DirectoryRoleMapping.role`, including unique external identifiers and the 255-character group-name limit.
- [X] T025 [US3] Implement atomic SCIM group create/read/list/replace/PATCH/delete commands in `server/commands/directorySync/groupProvisioner.ts`; validate all member references belong to the connected workspace before mutation, preserve `GroupUser` membership semantics, and apply the external-ID/name conflict rules in `data-model.md` `DirectoryGroup.externalId` and `Group.name`.
- [X] T026 [US3] Implement SCIM Group routes and supported `displayName eq`/`id eq` filtering in `server/routes/scim/groups.ts`, and mount them through `server/routes/scim/index.ts`; keep group PATCH changes atomic and prevent API access outside the authenticated connection's workspace.
- [X] T027 [US3] Prevent manual rename/edit of directory-managed groups in `server/commands/groupUpdater.ts` and `server/policies/group.ts`, using the `DirectoryGroup.groupId` provenance mapping while leaving non-directory groups unchanged.
- [X] T028 [US3] Implement role resolution and bounded role-recalculation worker in `server/commands/directorySync/roleResolver.ts` and `server/queues/tasks/RecalculateDirectoryRolesTask.ts`; apply explicit role, highest mapped role, then default role, and schedule recalculation after mapping/default-role commits using the allowed role values in `data-model.md` `DirectoryUser.explicitRole`, `DirectoryRoleMapping.role`, and `DirectoryConnection.defaultRole`.
- [X] T029 [US3] Add role-mapping management RPC operations and UI in `server/routes/api/directorySync/roleMappings.ts`, `app/scenes/Settings/DirectorySync/RoleMappings.tsx`, `app/stores/DirectorySyncStore.ts`, and `app/scenes/Settings/DirectorySync/index.tsx`; reject unsupported roles before persistence and display effective mapping configuration.
- [X] T030 [US3] Expose directory ownership metadata to member settings and render the IdP-specific “Managed by” badge with read-only profile and role controls in `server/presenters/UserPresenter.ts`, `app/scenes/Settings/Users.tsx`, and `app/components/DirectoryManagedBadge.tsx`; unlock those controls when the connection is disabled.

**Checkpoint**: IdP groups and roles are synchronized in the connected workspace, with the documented precedence and edit restrictions.

---

## Phase 6: User Story 4 - Welcome new people and support sign-in (Priority: P2)

**Goal**: Give created and reactivated users a secure, reusable seven-day link that establishes ordinary Outline sessions and supports existing SSO linking.

**Independent Test**: Provision and reactivate an account in an SSO-only workspace, use its welcome link on two devices before seven days, verify both sessions and account home access, then verify expiry and linking of an unlinked verified SSO identity to the provisioned account.

### Implementation for User Story 4

- [X] T031 [P] [US4] Add `DirectoryWelcomeLink` model and migration in `server/models/DirectoryWelcomeLink.ts`, `server/models/index.ts`, and `server/migrations/`; implement `data-model.md` rules for `DirectoryWelcomeLink.userId`, `DirectoryWelcomeLink.tokenHash`, and `DirectoryWelcomeLink.expiresAt`, storing only a unique token digest and setting expiry exactly seven days after issue.
- [X] T032 [US4] Implement welcome-link issuance and redemption in `server/commands/directorySync/welcomeLink.ts` and `server/routes/auth/directoryWelcome.ts`; create an ordinary session for each valid use, allow multi-device use before expiry, and reject expired or suspended accounts.
- [X] T033 [US4] Add the Directory Sync welcome email template and send it after committed account creation/reactivation in `server/emails/templates/DirectoryWelcomeEmail.ts` and `server/commands/directorySync/userProvisioner.ts`; include the direct Get started link without exposing stored token hashes.
- [X] T034 [US4] Connect directory-managed verified-email SSO sign-in to the existing account-linking flow in `server/commands/accountProvisioner.ts`, and route directory email changes through the existing email-change notice flow in `server/commands/directorySync/userProvisioner.ts`.

**Checkpoint**: Newly provisioned and reactivated users can enter through the multi-use, time-limited link and existing SSO identities attach to the provisioned account.

---

## Phase 7: User Story 5 - Diagnose provisioning problems (Priority: P2)

**Goal**: Persist redacted SCIM request outcomes and allow authorized managers to search, inspect, and export 30-day history.

**Independent Test**: Generate successful and failing SCIM requests, inspect each request/response summary, filter by status, method, resource, email, and external ID, export the filtered results, and verify secrets are redacted and records older than 30 days are unavailable.

### Implementation for User Story 5

- [X] T035 [P] [US5] Add `DirectorySyncLog` model and migration in `server/models/DirectorySyncLog.ts`, `server/models/index.ts`, and `server/migrations/`; implement `data-model.md` field rules for `DirectorySyncLog.connectionId`, `DirectorySyncLog.occurredAt`, `DirectorySyncLog.method`, `DirectorySyncLog.path`, `DirectorySyncLog.resourceType`, `DirectorySyncLog.statusCode`, `DirectorySyncLog.durationMs`, `DirectorySyncLog.email`, `DirectorySyncLog.externalId`, `DirectorySyncLog.requestDetails`, and `DirectorySyncLog.responseDetails`, including the specified tenant/time and search indexes.
- [X] T036 [US5] Implement bounded, case-insensitive credential/password redaction and sanitized request/response summaries in `server/utils/directorySyncLogRedactor.ts`; remove Authorization data and redact nested authentication secrets before either persistence or display.
- [X] T037 [US5] Add SCIM request-finalization logging middleware in `server/routes/scim/middlewares/logRequest.ts` and `server/routes/scim/index.ts`; record success and failure results, duration, resource, searchable identity fields, and redacted bounded payloads, while ensuring log write failure cannot report a committed provisioning operation as rolled back.
- [X] T038 [US5] Implement authorized, paginated log listing and bounded stable-order JSON export in `server/routes/api/directorySync/logs.ts` and `server/commands/directorySync/logReader.ts`; support the contract filters and enforce the 30-day maximum query range.
- [X] T039 [US5] Add idempotent 30-day log-retention pruning in `server/queues/tasks/PruneDirectorySyncLogsTask.ts` and `server/queues/tasks/base/CronTask.ts`, using `data-model.md` `DirectorySyncLog.occurredAt` as the retention timestamp.
- [X] T040 [US5] Build searchable synchronization log, request/response details, and filtered JSON export UI in `app/scenes/Settings/DirectorySync/Logs.tsx`, `app/stores/DirectorySyncStore.ts`, and `app/scenes/Settings/DirectorySync/index.tsx`; display only the redacted server representation.

**Checkpoint**: Admins and directory managers can investigate and export recent request history without access to bearer credentials or password data.

---

## Phase 8: User Story 6 - Keep company workspaces in sync (Priority: P2)

**Goal**: Propagate directory profile and lifecycle changes to eligible same-domain company accounts while keeping roles and groups local.

**Independent Test**: Connect workspace A and update a person with same-email accounts in an allowed-domain workspace B; verify name, email, title, photo, and active state update in both, role/group changes occur only in A, and accounts outside the eligible company scope remain unchanged.

### Implementation for User Story 6

- [X] T041 [US6] Implement eligible company-workspace discovery and ordered user resolution (connected workspace first, then shared allowed email domains) in `server/commands/directorySync/companyUserResolver.ts`; support SCIM identifiers from eligible workspaces without allowing out-of-scope account access, following `data-model.md` `DirectoryUser.userId` and `DirectoryUser.externalId` matching rules.
- [X] T042 [US6] Extend the transactional user provisioner to propagate only name, email, title, photo, and active state to same-email accounts in eligible workspaces in `server/commands/directorySync/userProvisioner.ts`; keep role and group changes local to the connected workspace and leave unmatched or unrelated accounts untouched.

**Checkpoint**: Directory profile and lifecycle updates reach only eligible company accounts, with role and group assignment confined to the connected workspace.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Confirm provider compatibility, operational limits, and the feature's end-to-end completion criteria.

- [X] T043 [P] Add any remaining provider request normalization in `server/utils/scim/ScimUser.ts` and `server/routes/scim/users.ts` for Okta, Microsoft Entra ID, JumpCloud, and OneLogin variants documented by `research.md` and `quickstart.md`, without weakening SCIM validation or atomicity.
- [X] T044 Review query plans and bounded worker/page behavior for 9,000 assigned people in `server/commands/directorySync/roleResolver.ts`, `server/commands/directorySync/userProvisioner.ts`, and `server/utils/scim/ScimHelper.ts`; add or adjust feature indexes only where existing schema indexes do not satisfy `data-model.md` lookup patterns.
- [X] T045 Validate the complete implementation against `specs/001-directory-sync/quickstart.md`, the SCIM contract in `specs/001-directory-sync/contracts/scim-v2.openapi.yaml`, and the management API contract in `specs/001-directory-sync/contracts/admin-api.md`; resolve any mismatch in the corresponding implementation files.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; route registration provides the entry points for feature work.
- **Foundational (Phase 2)**: Depends on setup; connection persistence, shared DTOs, token auth, SCIM parsing, and feature checks block all story work.
- **User Stories (Phases 3-8)**: Depend on foundational completion. Story phases are listed in the priority order from `spec.md`.
- **Polish (Phase 9)**: Depends on the stories selected for delivery; the full quickstart validation requires all six stories.

### User Story Dependencies

- **US1 (P1)**: Can begin after Phase 2. It can be independently exercised with an enabled connection; the settings UI from US2 is the production path for creating that connection.
- **US2 (P1)**: Can begin after Phase 2. It can be delivered independently and is the operational setup path for US1 and US3.
- **US3 (P1)**: Depends on Phase 2 and the identity model/SCIM foundation from US1 for role assignment to managed users; group provisioning itself remains independently scoped to the connected workspace.
- **US4 (P2)**: Depends on US1's create/reactivate lifecycle hooks and existing account/session flows.
- **US5 (P2)**: Depends on Phase 2 SCIM route registration and management authorization; request capture can be built alongside the story implementation but requires SCIM handlers to produce operational entries.
- **US6 (P2)**: Extends US1's user resolution and transactional profile/lifecycle provisioning.

### Parallel Opportunities

- T003 and T005 can be implemented in parallel with T002 once route setup is complete.
- In US1, T007, T009, and T013 touch separate files and can proceed in parallel; T010 and T011 follow their prerequisites.
- In US2, T018 can proceed alongside T022; T019 and T020 must precede management RPC completion, and the UI actions depend on those RPC shapes.
- In US3, T024 begins the group data layer; T028 role resolution can proceed against the shared DTO and mapping definitions, while group routes depend on T025.
- In US4, T031 can be developed alongside the account-linking portion of T034; issuance/redemption and email integration follow the persistence layer.
- In US5, T035 and T036 can proceed in parallel; middleware, query/export operations, and the UI then use the stored redacted record shape.
- US2, US3, and US5 can be assigned to separate developers after foundational interfaces are agreed, though US3's managed-user role writes rely on US1's identity mapping.

## Parallel Example: User Story 1

```text
Task: T007 Add DirectoryUser model and migration in server/models/DirectoryUser.ts and server/migrations/
Task: T009 Implement SCIM User input normalization in server/utils/scim/ScimUser.ts
Task: T013 Add CredentialHandover model and migration in server/models/CredentialHandover.ts and server/migrations/
```

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Phase 1 and Phase 2 so routes, connection storage, token authentication, and shared SCIM helpers are available.
2. Complete Phase 3 (US1) and validate the SCIM user lifecycle and credential handover independently using an enabled connection.
3. Complete Phase 4 (US2) to provide the secure production connection setup and management path.
4. Deliver US3 next for group-based roles, then add the P2 welcome, diagnostics, and cross-workspace increments.

### Incremental Delivery

1. Setup + Foundational → SCIM and management foundations ready.
2. US1 → account provisioning and safe offboarding MVP.
3. US2 → admin connection lifecycle and narrow manager access.
4. US3 → synchronized groups, roles, and managed member settings.
5. US4, US5, and US6 → welcome access, diagnostics, and company-wide profile/lifecycle propagation.
6. Polish → provider conformance, 9,000-user capacity review, and quickstart validation.

## Notes

- Every task has a checkbox, sequential ID, required story label where applicable, and at least one concrete implementation path.
- `[P]` marks only tasks whose files and prerequisites permit independent work.
- No test implementation tasks are included; independent test criteria are defined per story and automated validation follows repository conventions.
- `data-model.md` is canonical for field limits, nullability, enums, uniqueness, and timing constraints; implementing persistence tasks cite the affected `Entity.field` definitions.
