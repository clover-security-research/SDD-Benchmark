---
description: "Task list for Directory Sync implementation"
---

# Tasks: Directory Sync (SCIM 2.0 Provisioning)

**Input**: Design documents from `/specs/001-directory-sync/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/scim.yaml`, `quickstart.md`

**Tests**: Focused Vitest tasks are included because `plan.md` explicitly requires collocated server and app tests.

**Organization**: Tasks are grouped by user story. Shared connection and group identity persistence is established in the foundation; each story then implements its independently verifiable behavior.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel because it touches a separate file and has no incomplete-task dependency.
- **[Story]**: User story label corresponding to `spec.md`.
- Descriptions identify implementation paths and cite constrained data-model fields where applicable.

## Phase 1: Setup (Shared Types)

**Purpose**: Establish shared types and validation primitives used across server and client code.

- [X] T001 [P] Define directory provider, role, connection, and diagnostic types in `shared/types/Directory.ts` and role/configuration validation in `shared/validations.ts`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Persist and authenticate workspace-scoped connections and register the public SCIM route outside the signed-in RPC API.

- [X] T002 Create `DirectoryConnection` and `DirectoryGroup` Sequelize models and their base tables/indexes in `server/models/DirectoryConnection.ts`, `server/models/DirectoryGroup.ts`, and `server/migrations/20261222120000-create-directory-connections-and-groups.js`; follow `specs/001-directory-sync/data-model.md` for `DirectoryConnection.id`, `DirectoryConnection.teamId`, `DirectoryConnection.provider`, `DirectoryConnection.enabled`, `DirectoryConnection.credentialHash`, `DirectoryConnection.previousCredentialHash`, `DirectoryConnection.previousCredentialExpiresAt`, `DirectoryConnection.defaultRole`, `DirectoryConnection.createdAt`, `DirectoryConnection.updatedAt`, `DirectoryGroup.id`, `DirectoryGroup.connectionId`, `DirectoryGroup.groupId`, `DirectoryGroup.externalId`, `DirectoryGroup.displayName`, `DirectoryGroup.createdAt`, and `DirectoryGroup.updatedAt`.
- [X] T003 Implement workspace-scoped SCIM bearer authentication, current/previous credential resolution, disabled-connection rejection, and SCIM authentication errors in `server/middlewares/directoryScimAuthentication.ts`.
- [X] T004 Register the public `/scim/v2` router before the frontend catch-all and outside `server/routes/api/index.ts` in `server/routes/index.ts`.

**Checkpoint**: Connection credentials resolve to one workspace and the public SCIM route is mounted; user-story work can begin.

---

## Phase 3: User Story 1 - Provision and offboard people (Priority: P1)

**Goal**: Create or link people, keep their managed profile current, suspend and reactivate accounts safely, and provide repeatable welcome sign-in.

**Independent Test**: Use the SCIM routes to create, update, deactivate, and reactivate one person; confirm account linking/creation, profile and email-change behavior, suspension without content deletion, welcome-link sign-in on multiple devices, and filtered/paginated lookup behavior.

### Tests for User Story 1

- [X] T005 [P] [US1] Cover discovery, user resource CRUD, supported filters, pagination, unsupported-filter errors, and connection/user model constraints in `server/routes/scim/index.test.ts`, `server/models/DirectoryConnection.test.ts`, and `server/models/DirectoryUser.test.ts`.
- [X] T006 [P] [US1] Cover case-insensitive account linking, retries, profile/email changes, suspension/reactivation, retained content, and welcome-email behavior in `server/commands/directoryProvisioner.test.ts` and `server/emails/templates/directoryWelcomeEmail.test.ts`.

### Implementation for User Story 1

- [X] T007 [US1] Create `DirectoryUser` and `DirectoryWelcomeToken` models and persistence in `server/models/DirectoryUser.ts`, `server/models/DirectoryWelcomeToken.ts`, and `server/migrations/20261222130000-create-directory-users-and-welcome-tokens.js`; follow `specs/001-directory-sync/data-model.md` for `DirectoryUser.id`, `DirectoryUser.connectionId`, `DirectoryUser.userId`, `DirectoryUser.externalId`, `DirectoryUser.explicitRole`, `DirectoryUser.createdAt`, `DirectoryUser.updatedAt`, `DirectoryWelcomeToken.id`, `DirectoryWelcomeToken.userId`, `DirectoryWelcomeToken.tokenHash`, `DirectoryWelcomeToken.expiresAt`, and `DirectoryWelcomeToken.createdAt`.
- [X] T008 [US1] Implement transactional user provisioning, case-insensitive connected-workspace matching, username/primary-email validation, profile and email updates, idempotency, suspension, and reactivation in `server/commands/directoryProvisioner.ts`.
- [X] T009 [US1] Implement hashed seven-day repeatable welcome tokens, welcome and email-change messages, and direct multi-device sign-in in `server/commands/directoryWelcomeTokenCreator.ts`, `server/routes/auth/directoryWelcome.ts`, and `server/emails/templates/directoryWelcomeEmail.ts`.
- [X] T010 [US1] Implement SCIM discovery, User CRUD, provider payload normalization, equality-filter validation, and bounded `startIndex`/`count` pagination in `server/routes/scim/discovery.ts`, `server/routes/scim/users.ts`, `server/routes/scim/schema.ts`, and `server/routes/scim/presenters.ts` according to `specs/001-directory-sync/contracts/scim.yaml`.

**Checkpoint**: User provisioning and offboarding work through SCIM independently of group-role mapping and administrative settings.

---

## Phase 4: User Story 2 - Manage a directory connection and access mapping (Priority: P1)

**Goal**: Let admins enable/disable Directory Sync and delegate narrowly scoped connection, credential, and role-rule management.

**Independent Test**: Enable the feature as an eligible admin, grant a directory manager, and verify that connection and credential settings work while unrelated admin settings remain inaccessible; revoke the grant and verify access ends.

### Tests for User Story 2

- [X] T011 [P] [US2] Cover feature eligibility, manager delegation, scoped permissions, grant revocation, settings UI, and managed-member read-only display in `server/policies/DirectoryManagerPolicy.test.ts`, `app/scenes/Settings/DirectorySync.test.tsx`, and `app/scenes/Settings/Users.test.tsx`.
- [X] T012 [P] [US2] Cover credential generation/rotation one-time display, one-hour overlap, disable revocation, and role-rule updates in `server/routes/api/directory/directory.test.ts`.

### Implementation for User Story 2

- [X] T013 [US2] Create `DirectoryManager` and `DirectoryRoleRule` models and migrations in `server/models/DirectoryManager.ts`, `server/models/DirectoryRoleRule.ts`, and `server/migrations/20261222140000-create-directory-managers-and-role-rules.js`; follow `specs/001-directory-sync/data-model.md` for `DirectoryManager.id`, `DirectoryManager.teamId`, `DirectoryManager.userId`, `DirectoryManager.createdById`, `DirectoryManager.createdAt`, `DirectoryRoleRule.id`, `DirectoryRoleRule.connectionId`, `DirectoryRoleRule.directoryGroupId`, and `DirectoryRoleRule.role`.
- [X] T014 [US2] Implement admin-only enable/disable and manager grants, manager-scoped connection and role-rule actions, cloud plan/rollout and self-hosted hide checks, one-time credential rotation responses, and recalculation scheduling in `server/policies/DirectoryManagerPolicy.ts`, `server/commands/directoryConnectionUpdater.ts`, `server/commands/directoryManagerCreator.ts`, `server/commands/directoryManagerDeleter.ts`, `server/routes/api/directory/connections.ts`, `server/routes/api/directory/managers.ts`, and `server/routes/api/directory/roleRules.ts`.
- [X] T015 [US2] Build Directory Sync connection, provider instructions, credential rotation, role-rule, manager, and sync-status settings UI with typed actions and state in `app/scenes/Settings/DirectorySync.tsx`, `app/actions/definitions/directory.ts`, `app/models/DirectoryConnection.ts`, and `app/stores/DirectoryStore.ts`; add its settings navigation and eligibility visibility in `app/scenes/Settings/Authentication.tsx` and `app/hooks/useSettingsConfig.ts`.
- [X] T016 [US2] Make directory-managed profile and role fields read-only with the managing-provider indicator in `app/scenes/Settings/Users.tsx` and `app/scenes/Settings/components/UsersTable.tsx`.

**Checkpoint**: Admins control feature availability and delegation; directory managers can operate directory settings without broader workspace privileges.

---

## Phase 5: User Story 3 - Keep roles, groups, and workspace access aligned (Priority: P1)

**Goal**: Synchronize provider groups and memberships, calculate roles by the specified precedence, and propagate only profile/active state across shared-domain workspaces.

**Independent Test**: Provision groups and memberships, apply explicit and overlapping role rules, modify membership/rules, and verify the highest role wins in the connected workspace while same-person profile/active changes propagate only through shared allowed domains.

### Tests for User Story 3

- [X] T017 [P] [US3] Cover group create/replace/patch/delete, idempotent membership replacement, truncation, managed-group edit restrictions, group route behavior, and membership model constraints in `server/commands/directoryGroupProvisioner.test.ts`, `server/routes/scim/groups.test.ts`, and `server/models/DirectoryGroupUser.test.ts`.
- [X] T018 [P] [US3] Cover explicit/group/default role precedence, role-rule model constraints, and shared-domain propagation boundaries in `server/commands/directoryRoleRecalculator.test.ts` and `server/models/DirectoryRoleRule.test.ts`.

### Implementation for User Story 3

- [X] T019 [US3] Create `DirectoryGroupUser` model, migration, uniqueness constraint, and reverse membership index in `server/models/DirectoryGroupUser.ts` and `server/migrations/20261222150000-create-directory-group-users.js`; follow `specs/001-directory-sync/data-model.md` for `DirectoryGroupUser.directoryUserId`, `DirectoryGroupUser.directoryGroupId`, and `DirectoryGroupUser.createdAt`.
- [X] T020 [US3] Implement transactional, idempotent group and membership synchronization, display-name truncation, and local managed-group edit restrictions in `server/commands/directoryGroupProvisioner.ts` and `server/models/Group.ts`.
- [X] T021 [US3] Implement role resolution (explicit role, highest mapped role, default), bounded affected-user recalculation, and shared-allowed-domain profile/active propagation using the pre-change email in `server/commands/directoryRoleRecalculator.ts` and `server/commands/directoryWorkspacePropagator.ts`.
- [X] T022 [US3] Implement SCIM Group CRUD, Group discovery metadata, and User group references in `server/routes/scim/groups.ts`, `server/routes/scim/discovery.ts`, and `server/routes/scim/presenters.ts` according to `specs/001-directory-sync/contracts/scim.yaml`.

**Checkpoint**: Group membership, role precedence, and cross-workspace profile/status behavior are independently verifiable.

---

## Phase 6: User Story 4 - Diagnose provisioning problems (Priority: P2)

**Goal**: Record redacted provisioning diagnostics, support filtered views and JSON exports, and remove records after 30 days.

**Independent Test**: Submit successful and failed provisioning requests, filter and export matching records, verify secrets are redacted in both forms, and confirm records beyond the retention period are unavailable.

### Tests for User Story 4

- [X] T023 [P] [US4] Cover diagnostic model constraints, request-boundary secret redaction, filtered query parity, export shape, and 30-day cleanup in `server/commands/directoryProvisioningLogger.test.ts`, `server/models/DirectoryProvisioningRecord.test.ts`, and `server/queues/tasks/directoryProvisioningRecordDeleter.test.ts`.
- [X] T024 [P] [US4] Cover directory manager authorization, filters for status/method/resource/email/external ID, and sync log UI behavior in `server/routes/api/directory/logs.test.ts` and `app/scenes/Settings/DirectorySyncLogs.test.tsx`.

### Implementation for User Story 4

- [X] T025 [US4] Create immutable provisioning diagnostic model, indexes, and retention fields in `server/models/DirectoryProvisioningRecord.ts` and `server/migrations/20261222160000-create-directory-provisioning-records.js`; follow `specs/001-directory-sync/data-model.md` for `DirectoryProvisioningRecord.id`, `DirectoryProvisioningRecord.connectionId`, `DirectoryProvisioningRecord.occurredAt`, `DirectoryProvisioningRecord.method`, `DirectoryProvisioningRecord.path`, `DirectoryProvisioningRecord.operation`, `DirectoryProvisioningRecord.resourceType`, `DirectoryProvisioningRecord.statusCode`, `DirectoryProvisioningRecord.durationMs`, `DirectoryProvisioningRecord.email`, `DirectoryProvisioningRecord.externalId`, `DirectoryProvisioningRecord.requestDetails`, and `DirectoryProvisioningRecord.responseDetails`.
- [X] T026 [US4] Redact authentication secrets before persistence and record request/response outcomes at the SCIM boundary in `server/middlewares/directoryScimDiagnostics.ts` and `server/commands/directoryProvisioningLogger.ts`.
- [X] T027 [US4] Implement manager-authorized diagnostic filters, a shared presenter/query for screen and JSON export, and 30-day cleanup task scheduling in `server/routes/api/directory/logs.ts`, `server/queues/tasks/directoryProvisioningRecordDeleter.ts`, and `server/queues/tasks/index.ts`.
- [X] T028 [US4] Build the searchable sync log, filter controls, detail view, and matching JSON download in `app/scenes/Settings/DirectorySyncLogs.tsx`, `app/actions/definitions/directory.ts`, and `app/stores/DirectoryStore.ts`.

**Checkpoint**: A directory manager can diagnose and export provisioning requests without exposing bearer credentials or password values.

---

## Phase 7: User Story 5 - Preserve integrations during offboarding (Priority: P2)

**Goal**: Keep API/OAuth integrations usable for a 14-day reassignment window while interactive access stops immediately, then revoke the credentials and notify admins daily.

**Independent Test**: Deactivate a person with API keys and connected-app authorizations; verify immediate session/collaboration denial, temporary integration use and admin reassignment actions, then rejection after expiry.

### Tests for User Story 5

- [X] T029 [P] [US5] Cover handover model constraints, suspended-user API/OAuth validity, immediate interactive denial, reassignment, expiry revocation, and daily notice delivery in `server/middlewares/authentication.test.ts`, `server/commands/directoryCredentialHandover.test.ts`, and `server/queues/tasks/directoryCredentialHandover.test.ts`.

### Implementation for User Story 5

- [X] T030 [US5] Add or derive credential-specific handover expiry for API keys and OAuth authorizations and set it on directory deactivation in `server/models/ApiKey.ts`, `server/models/OAuthAuthentication.ts`, `server/commands/directoryProvisioner.ts`, and `server/migrations/20261222170000-add-directory-handover-expiry.js`; follow the `Integration credential handover` definition in `specs/001-directory-sync/data-model.md` for `ApiKey.handoverUntil` and `OAuthAuthentication.handoverUntil`.
- [X] T031 [US5] Implement the narrow suspended-user integration-authentication exception, expiry revocation task, and daily admin handover notice with reassignment actions in `server/middlewares/authentication.ts`, `server/commands/directoryCredentialHandover.ts`, `server/queues/tasks/directoryCredentialHandover.ts`, and `server/emails/templates/directoryCredentialHandoverEmail.ts`.
- [X] T032 [US5] Add the admin handover list and reassignment actions for eligible API keys and connected applications in `server/routes/api/directory/handover.ts` and `app/scenes/Settings/DirectoryHandover.tsx`.

**Checkpoint**: Integration credentials expire at the handover deadline while suspended users retain no interactive access.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Complete provider validation, scale checks, and implementation guidance across the feature.

- [X] T033 Add provider conformance coverage for Okta, Microsoft Entra ID, JumpCloud, and OneLogin payload variations in `server/routes/scim/providers.test.ts`.
- [X] T034 Validate the 9,000-person repeated lookup/import workload, bounded pagination, and one-minute role recalculation target in `server/commands/directoryProvisioner.performance.test.ts` and `server/commands/directoryRoleRecalculator.performance.test.ts`.
- [X] T035 Update `specs/001-directory-sync/quickstart.md` with final route setup, feature-gate configuration, and the verified focused commands and acceptance sequence.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; shared types and validation can start immediately.
- **Foundational (Phase 2)**: Depends on Setup; connection persistence, bearer authentication, and public route registration block SCIM stories.
- **User Stories (Phase 3+)**: Depend on the foundation. Stories 1 and 2 can begin independently. Story 3 uses the role-rule model introduced by Story 2, and Story 2's usable group mapping depends on group records from Story 3. Story 4 depends on the SCIM request boundary from Story 1. Story 5 depends on Story 1 suspension behavior.
- **Polish (Phase 8)**: Depends on all stories included in the release.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; no dependency on another user story.
- **US2 (P1)**: Starts after Phase 2 for connection and manager administration; group-rule selection is complete with the directory groups delivered in US3.
- **US3 (P1)**: Starts after Phase 2 and consumes the `DirectoryRoleRule` model/API delivered by US2.
- **US4 (P2)**: Depends on US1's SCIM boundary for complete request diagnostics; its log API/UI is independently testable with recorded requests.
- **US5 (P2)**: Depends on US1's user deactivation command and connection identity.

### Within Each User Story

- Write the listed story tests before implementing their corresponding commands, routes, and UI.
- Complete persistence before command logic, command logic before route integration, and APIs before dependent UI.
- A story is complete when its independent test criteria pass without requiring later-story behavior, except for the explicitly noted group-rule and integration dependencies.

### Parallel Opportunities

- T001 can run in parallel with migration/model preparation after confirming shared type ownership.
- Within US1, T005 and T006 can run in parallel; after T007, command, welcome, and SCIM route work can be split by file ownership.
- Within US2, T011 and T012 can run in parallel; manager policy/API and settings UI work can proceed in parallel after action shapes are agreed.
- Within US3, T017 and T018 can run in parallel; group synchronization and role/workspace propagation touch separate command files after T019.
- Within US4, T023 and T024 can run in parallel; the API/log UI can proceed after query/presenter shapes are agreed.
- US1 and US2 foundations can proceed in parallel after Phase 2; US4 logging and US5 handover can begin once their stated upstream interfaces are available.

## Parallel Example: User Story 1

```text
Task: T005 protocol route tests in server/routes/scim/index.test.ts
Task: T006 provisioning command tests in server/commands/directoryProvisioner.test.ts
After T007, split implementation by file ownership:
Task: T008 provisioning logic in server/commands/directoryProvisioner.ts
Task: T009 welcome flow in server/commands/directoryWelcomeTokenCreator.ts and server/routes/auth/directoryWelcome.ts
Task: T010 SCIM user/discovery routes in server/routes/scim/
```

## Parallel Example: User Story 3

```text
Task: T017 group provisioning tests in server/commands/directoryGroupProvisioner.test.ts
Task: T018 role and propagation tests in server/commands/directoryRoleRecalculator.test.ts
After T019, split implementation by file ownership:
Task: T020 group synchronization in server/commands/directoryGroupProvisioner.ts
Task: T021 role and workspace propagation in server/commands/directoryRoleRecalculator.ts
Task: T022 SCIM group routes in server/routes/scim/groups.ts
```

## Implementation Strategy

### MVP First (User Story 1 with Required Connection Setup)

1. Complete Phase 1 and Phase 2.
2. Complete US1, then verify the create/update/offboard/reactivate and welcome-link journey independently.
3. Include the minimum US2 enablement and credential setup needed to configure a connection in a usable deployment.
4. Deliver US2 and US3 next for delegated operation and complete group-role alignment.

### Incremental Delivery

1. Foundation + US1 delivers SCIM user provisioning and safe offboarding.
2. US2 adds feature controls, delegated management, and connection settings.
3. US3 adds group synchronization, role precedence, and shared-domain propagation.
4. US4 adds diagnostics and export; US5 adds integration handover.
5. Complete the provider conformance and scale checks before general availability.

### Suggested MVP Scope

US1 is the product MVP, with the minimum US2 enablement, feature eligibility, and credential setup required to create and operate a Directory Connection. Keep group-role mapping, diagnostics, and handover as subsequent increments.
