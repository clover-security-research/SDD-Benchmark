---

description: "Task list for Directory Sync"
---

# Tasks: Directory Sync (SCIM 2.0 Provisioning)

**Input**: Design documents from `/specs/001-directory-sync/`

**Prerequisites**: plan.md and spec.md; research.md, data-model.md, contracts/scim-openapi.yaml, quickstart.md

**Tests**: No test implementation tasks are included because the feature specification does not explicitly request TDD or test tasks. Use the independent test criteria in each story phase when implementation is validated.

**Organization**: Tasks are grouped by user story so each story can be delivered as an independently verifiable increment after shared prerequisites.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other tasks marked [P] in the same phase because they touch separate files and have no unfinished dependencies.
- **[Story]**: User story from spec.md (US1–US5).
- Each task names the implementation file or migration path.

## Phase 1: Setup

**Purpose**: Establish the planned feature module entry points in the existing monorepo.

- [X] T001 Create the SCIM and Directory Sync API module entry points in `server/routes/api/scim/index.ts` and `server/routes/api/directorySync/index.ts`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Add connection and person persistence, eligibility, and the shared SCIM boundary required by all user stories.

- [X] T002 Create the DirectoryConnection migration in `server/migrations/<timestamp>-create-directory-connection.ts`, enforcing the one-row-per-workspace constraint from `data-model.md` `DirectoryConnection.teamId` and storing token hashes and the one-hour prior-token expiry from `data-model.md` `DirectoryConnection.currentTokenHash`, `DirectoryConnection.previousTokenHash`, and `DirectoryConnection.previousTokenExpiresAt`.
- [X] T003 Implement and register the DirectoryConnection Sequelize model in `server/models/DirectoryConnection.ts` and `server/models/index.ts`, including workspace ownership and enabled state.
- [X] T004 Create the DirectoryPerson migration and model in `server/migrations/<timestamp>-create-directory-person.ts` and `server/models/DirectoryPerson.ts`; enforce the unique pairs and nullable lifecycle/role fields specified by `data-model.md` `DirectoryPerson.connectionId`, `DirectoryPerson.externalId`, `DirectoryPerson.userId`, `DirectoryPerson.explicitRole`, `DirectoryPerson.deactivatedAt`, and `DirectoryPerson.handoverEndsAt`.
- [X] T005 Add nullable `User.title` persistence and presenter support in `server/migrations/<timestamp>-add-title-to-users.ts`, `server/models/User.ts`, and the user presenters that expose profile data, following `data-model.md` `User.title`.
- [X] T006 [P] Add the Directory Sync cloud entitlement and self-hosted installation setting in `shared/types/plans.ts`, `shared/utils/PlanHelper.ts`, `server/routes/api/installation/installation.ts`, and the workspace availability checks in `server/models/Team.ts`.
- [X] T007 Implement workspace-scoped SCIM bearer authentication in `server/routes/api/scim/authentication.ts`, resolving only enabled DirectoryConnection records and accepting current and unexpired previous token hashes.
- [X] T008 Implement SCIM response/error helpers and register the dedicated `/api/scim/v2` router in `server/routes/api/scim/index.ts` and `server/routes/api/index.ts`, using the response media type and error shapes in `specs/001-directory-sync/contracts/scim-openapi.yaml`.
- [X] T009 [P] Implement the allowlisted SCIM equality-filter parser and bounded `startIndex`/`count` pagination helpers in `server/routes/api/scim/filter.ts` and `server/routes/api/scim/pagination.ts`; return `invalidFilter` for unsupported attributes or expressions.

**Checkpoint**: Workspace connections, Directory Sync eligibility, SCIM authentication, and shared protocol helpers are ready for story work.

---

## Phase 3: User Story 1 - Remove access when someone leaves (Priority: P1)

**Goal**: Directory deactivation immediately ends web and collaboration access, propagates suspension across linked workspaces, and gives API keys and connected apps a 14-day handover.

**Independent Test**: Deactivate a managed person and verify connected and shared-domain linked accounts are suspended, web sessions and collaboration stop, content remains, and API/OAuth credentials work only until their handover deadline; then verify notice, reassignment, and expiry behavior.

### Implementation for User Story 1

- [X] T010 [P] [US1] Create the DirectoryHandover migration and model in `server/migrations/<timestamp>-create-directory-handovers.ts` and `server/models/DirectoryHandover.ts`, enforcing the credential/deactivation uniqueness and nullable reassignment/completion fields from `data-model.md` `DirectoryHandover.teamId`, `DirectoryHandover.directoryPersonId`, `DirectoryHandover.credentialType`, `DirectoryHandover.credentialId`, `DirectoryHandover.expiresAt`, `DirectoryHandover.reassignedToId`, and `DirectoryHandover.completedAt`.
- [X] T011 [US1] Implement the transactional deactivation/reactivation command in `server/commands/directoryDeactivator.ts`, resolving accounts through `TeamDomain` shared allowed domains and changing activation state across linked workspaces while keeping role and group effects workspace-local.
- [X] T012 [US1] Integrate immediate browser-session and collaboration revocation with the directory lifecycle in `server/commands/directoryDeactivator.ts`, rotating session secrets and emitting the existing user/session events without deleting handover credentials.
- [X] T013 [US1] Add the 14-day API-key and OAuth authentication grace check in `server/middleware/authentication.ts` and `server/utils/authentication.ts`, enforcing expiry at request time even if scheduled cleanup has not run.
- [X] T014 [P] [US1] Implement the daily administrator handover notice and expired-credential revocation task in `server/queues/tasks/directoryCredentialHandover.ts` and register its schedule in `server/queues/schedule.ts`; store `DirectoryHandover.expiresAt` and permit reassignment only to an active user in the same workspace as defined in `data-model.md`.
- [X] T015 [P] [US1] Implement the audited credential/authorization reassignment command and authorized RPC action in `server/commands/directoryCredentialHandover.ts` and `server/routes/api/directorySync/reassignCredential.ts`, updating `DirectoryHandover.reassignedToId` and `DirectoryHandover.completedAt`.
- [X] T016 [US1] Ensure Directory Sync deactivation preserves documents and ordinary account content by applying the directory-owned suspension transition only in `server/commands/directoryDeactivator.ts` and its existing suspension/session integrations.

**Checkpoint**: Offboarding and reactivation work independently of settings UI and sync-log browsing.

---

## Phase 4: User Story 2 - Prepare new people before their first sign-in (Priority: P1)

**Goal**: Provision or link accounts from SCIM user resources, apply supported profile data, and provide a reusable seven-day welcome link.

**Independent Test**: Create a new user and provision an existing case-insensitive email account; verify no duplicate is created, final SCIM reads show the managed profile, a welcome email is sent, and its link signs in repeatedly across devices until expiry.

### Implementation for User Story 2

- [X] T017 [P] [US2] Implement SCIM User serialization and schema constants in `server/routes/api/scim/serializers/user.ts`, including the Outline role extension and final-state representations described by `specs/001-directory-sync/contracts/scim-openapi.yaml`.
- [X] T018 [P] [US2] Implement the user provisioning command in `server/commands/directoryProvisioner.ts` to create a new account or link a case-insensitive email match in the connected workspace, enforcing `userName` and primary work email equality and workspace-scoped email lookup from the validation rules in `data-model.md` `DirectoryPerson.userId` and `User.email`.
- [X] T019 [P] [US2] Create the DirectoryWelcomeLink migration and model in `server/migrations/<timestamp>-create-directory-welcome-links.ts` and `server/models/DirectoryWelcomeLink.ts`, storing only token hashes and enforcing seven-day expiry, repeat redemption, and nullable revocation from `data-model.md` `DirectoryWelcomeLink.userId`, `DirectoryWelcomeLink.tokenHash`, `DirectoryWelcomeLink.expiresAt`, and `DirectoryWelcomeLink.revokedAt`.
- [X] T020 [US2] Normalize supported provider request variations and apply managed names, email, title, photo, active values, patch forms, ignored passwords, and full PUT replacement in `server/routes/api/scim/normalizers/user.ts` and `server/commands/directoryProvisioner.ts`.
- [X] T021 [US2] Implement SCIM User create, read, search, PUT, PATCH, and DELETE handlers in `server/routes/api/scim/users.ts`, connecting the serializer, filter parser, provisioning command, and contract response codes.
- [X] T022 [US2] Implement welcome-link issuance, hashing, and the DirectoryWelcomeEmail template in `server/commands/directoryWelcome.ts` and `server/emails/templates/DirectoryWelcomeEmail.ts`, issuing links for newly created and reactivated users after transaction commit.
- [X] T023 [US2] Implement repeatable welcome-link redemption and home-page sign-in in `server/routes/auth/directoryWelcome.ts` and register the route in `server/routes/auth/index.ts`, requiring an unexpired, unrevoked link and an eligible account.
- [X] T024 [US2] Trigger the existing email-change notification at the new address when a managed email changes in `server/commands/directoryProvisioner.ts`.

**Checkpoint**: SCIM user provisioning, profile updates, and first sign-in work without requiring the Directory Sync settings interface.

---

## Phase 5: User Story 3 - Let helpdesk staff manage Directory Sync (Priority: P2)

**Goal**: Administrators can grant narrow Directory Sync management permission, and permitted managers can operate the connection without broader administrator access.

**Independent Test**: Grant a regular member Directory Sync permission and verify they can manage the connection but cannot access unrelated administrator settings; rotate a token and verify one-time display and one-hour overlap; revoke permission and verify management requests are denied.

### Implementation for User Story 3

- [X] T025 [P] [US3] Create the DirectoryManager migration and model in `server/migrations/<timestamp>-create-directory-managers.ts` and `server/models/DirectoryManager.ts`, enforcing unique `DirectoryManager.teamId` plus `DirectoryManager.userId` and administrator-only assignment from `data-model.md`.
- [X] T026 [US3] Add a narrow Directory Sync management ability and policy checks in `server/policies/DirectorySyncPolicy.ts` and `server/policies/Ability.ts`, granting manager operations without changing the member's workspace role.
- [X] T027 [P] [US3] Implement administrator-only manager grant/revoke RPC actions in `server/routes/api/directorySync/managers.ts`, verifying team scope and recording the actor field from `data-model.md` `DirectoryManager.createdById`.
- [X] T028 [P] [US3] Implement manager-authorized connection settings, enable/disable, provider label, default role, service address, token generation, and rotation RPC actions in `server/routes/api/directorySync/connection.ts`; return each generated secret once and retain the prior hash for one hour.
- [X] T029 [US3] Build the Directory Sync connection settings screen in `app/scenes/Settings/DirectorySync.tsx` and register it in `app/routes/settings.tsx`, displaying the service URL, provider label, status, and one-time token copy action only to authorized managers.
- [X] T030 [US3] Build the administrator manager assignment controls in `app/scenes/Settings/DirectorySync/Managers.tsx` and connect them to `server/routes/api/directorySync/managers.ts`.
- [X] T031 [US3] Enforce disabled-connection behavior in `server/routes/api/scim/authentication.ts` and managed-member editability in `server/routes/api/directorySync/connection.ts`, preserving existing person state while revoking both token hashes.

**Checkpoint**: Directory Sync access is scoped to workspace administrators and assigned managers, with token and connection controls available.

---

## Phase 6: User Story 4 - Keep people, roles, and groups aligned (Priority: P2)

**Goal**: Synchronize provider groups and user roles, reevaluate role settings promptly, and propagate only profile and activation changes across linked workspaces.

**Independent Test**: Update a managed user's profile, explicit role, and groups; verify the connected workspace reflects the final profile, role precedence, and complete group membership, while a shared-domain workspace receives profile/activation changes only. Verify managed profile and group fields are read-only in Outline.

### Implementation for User Story 4

- [X] T032 [P] [US4] Create the DirectoryGroup migration and model in `server/migrations/<timestamp>-create-directory-groups.ts` and `server/models/DirectoryGroup.ts`, enforcing unique connection-scoped external/group identities and the 255-character group display-name limit from `data-model.md` `DirectoryGroup.connectionId`, `DirectoryGroup.teamId`, `DirectoryGroup.externalId`, `DirectoryGroup.groupId`, and the linked `Group.name`.
- [X] T033 [P] [US4] Create the DirectoryRoleMapping migration and model in `server/migrations/<timestamp>-create-directory-role-mappings.ts` and `server/models/DirectoryRoleMapping.ts`, enforcing unique `DirectoryRoleMapping.connectionId` plus `DirectoryRoleMapping.externalGroupId` and the allowed role values from `data-model.md` `DirectoryRoleMapping.role`.
- [X] T034 [P] [US4] Implement transactional group create/update/delete and complete membership replacement in `server/commands/directoryGroupProvisioner.ts`, preserving Outline group identity and truncating overlong names before persistence.
- [X] T035 [US4] Implement SCIM Group serialization and list, search, create, read, PUT, PATCH, and DELETE handlers in `server/routes/api/scim/serializers/group.ts` and `server/routes/api/scim/groups.ts`, returning membership only after the complete transaction commits.
- [X] T036 [P] [US4] Apply role precedence (explicit role, highest mapped group role, then connection default) in `server/commands/directoryProvisioner.ts`, restricting explicit and mapped values to Admin, Member, Viewer, or Guest as specified by `data-model.md` `DirectoryPerson.explicitRole` and `DirectoryRoleMapping.role`.
- [X] T037 [P] [US4] Implement role reevaluation command and queued task in `server/commands/directoryRoleReevaluator.ts` and `server/queues/tasks/directoryRoleReevaluator.ts`, scheduling affected managed users after role-setting changes and completing reevaluation within one minute.
- [X] T038 [US4] Implement authorized default-role and group-role mapping RPC actions in `server/routes/api/directorySync/roleMappings.ts`, and add editable mapping controls to `app/scenes/Settings/DirectorySync/RoleMappings.tsx`.
- [X] T039 [US4] Implement linked-workspace profile and activation propagation in `server/commands/directoryProfilePropagator.ts`, resolving same-email accounts only through shared allowed domains and resolving old email addresses before applying email changes.
- [X] T040 [US4] Mark directory-managed profile fields and roles as read-only for administrators and directory managers, and directory-managed group names/membership as read-only, in `app/scenes/Settings/Users.tsx` and `app/scenes/Settings/Groups.tsx`.

**Checkpoint**: Profile, role, and group state matches the identity provider within the connected workspace, with allowed profile/activation propagation to linked workspaces.

---

## Phase 7: User Story 5 - Diagnose directory synchronization (Priority: P3)

**Goal**: Managers can filter, inspect, and export recent provisioning request records without exposing bearer credentials.

**Independent Test**: Send successful and failing requests, then filter and export by status, method, resource, email, and external identifier; verify stored, displayed, and exported details have credentials masked and records older than 30 days are removed.

### Implementation for User Story 5

- [X] T041 [US5] Create the DirectorySyncLog migration and model in `server/migrations/<timestamp>-create-directory-sync-logs.ts` and `server/models/DirectorySyncLog.ts`, adding workspace/time and supported filter indexes and enforcing the 30-day retention behavior from `data-model.md` `DirectorySyncLog.teamId`, `DirectorySyncLog.occurredAt`, `DirectorySyncLog.method`, `DirectorySyncLog.path`, `DirectorySyncLog.resourceType`, `DirectorySyncLog.resourceId`, `DirectorySyncLog.email`, `DirectorySyncLog.externalId`, `DirectorySyncLog.statusCode`, `DirectorySyncLog.durationMs`, `DirectorySyncLog.requestHeaders`, `DirectorySyncLog.requestBody`, and `DirectorySyncLog.responseBody`.
- [X] T042 [US5] Capture each SCIM request and its final response in `server/routes/api/scim/logging.ts`, masking Authorization and bearer credential values before writing request or response JSON to `DirectorySyncLog`.
- [X] T043 [P] [US5] Implement authorized, workspace-scoped sync-log filtering and matching JSON export in `server/routes/api/directorySync/logs.ts`, using the same presented response shape for screen and download.
- [X] T044 [US5] Build the sync-log screen and filter/export controls in `app/scenes/Settings/DirectorySync/Logs.tsx` and connect it to `server/routes/api/directorySync/logs.ts`.
- [X] T045 [P] [US5] Implement daily cleanup of records older than 30 days in `server/queues/tasks/directorySyncLogRetention.ts` and register it in `server/queues/schedule.ts`.

**Checkpoint**: Managers can diagnose provisioning requests from retained, filtered records and safely export their details.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Close provider compatibility, security, performance, and operational gaps across the completed stories.

- [X] T046 Verify and complete contract coverage for all declared SCIM paths, headers, status codes, and response schemas in `specs/001-directory-sync/contracts/scim-openapi.yaml` and `server/routes/api/scim/index.ts`.
- [X] T047 Review workspace isolation, permission checks, secret handling, transaction boundaries, and after-commit side effects in `server/commands/directoryDeactivator.ts`, `server/routes/api/scim/authentication.ts`, and `server/routes/api/directorySync/connection.ts`.
- [X] T048 Validate the 9,000-person paged lookup and deactivation latency targets, then update operational validation steps in `specs/001-directory-sync/quickstart.md` if implementation behavior requires it.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Creates feature API entry points; no other feature work is required first.
- **Foundational (Phase 2)**: Depends on Setup and blocks every user story. It adds connection/person storage, feature eligibility, SCIM authentication, protocol responses, and filter/pagination helpers.
- **User Stories (Phase 3–7)**: Start after Phase 2. US1, US2, and US3 can proceed independently. US4 depends on the US2 provisioning command for managed people. US5 depends on US3 management authorization.
- **Polish (Phase 8)**: Depends on the user stories selected for delivery.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; no dependency on another story.
- **US2 (P1)**: Starts after Phase 2; no dependency on another story.
- **US3 (P2)**: Starts after Phase 2; no dependency on another story.
- **US4 (P2)**: Starts after Phase 2 and requires US2 provisioning behavior for managed people and group membership.
- **US5 (P3)**: Starts after Phase 2 and requires US3 manager authorization for log access.

### Within Each User Story

- Complete persistence before commands that depend on those records.
- Complete commands and serializers before their route handlers.
- Complete RPC actions before the corresponding settings controls.
- Apply group membership changes transactionally before returning successful SCIM responses.
- Schedule email and queue side effects after commit so a scheduling failure does not roll back a completed resource mutation.

### Parallel Opportunities

- After Phase 2, US1, US2, and US3 can be assigned independently.
- In US2, T017 (serializer), T018 (provisioner), and T019 (welcome-link persistence) use separate files and can begin in parallel.
- In US3, manager assignment persistence can start alongside US1 and US2 work after Phase 2.
- In US4, T032 (group persistence) and T033 (role-mapping persistence) use separate migrations/models and can proceed in parallel.
- In US5, T043 (log endpoint) and T045 (retention task) use separate files and can proceed in parallel after the log model is available.

## Parallel Examples by User Story

### User Story 1

```text
After T010 completes, start these independent files together:
Task T011: Implement deactivation in server/commands/directoryDeactivator.ts
Task T014: Implement handover notice and expiry in server/queues/tasks/directoryCredentialHandover.ts
Task T015: Implement handover reassignment in server/commands/directoryCredentialHandover.ts
```

### User Story 2

```text
Task T017: Implement SCIM User serialization in server/routes/api/scim/serializers/user.ts
Task T018: Implement account create/link behavior in server/commands/directoryProvisioner.ts
Task T019: Add DirectoryWelcomeLink persistence in server/models/DirectoryWelcomeLink.ts and its migration
```

### User Story 3

```text
After T025 and T026 complete, implement separate RPC files together:
Task T027: Implement manager assignment actions in server/routes/api/directorySync/managers.ts
Task T028: Implement connection settings actions in server/routes/api/directorySync/connection.ts
```

### User Story 4

```text
After T032 and T033 complete, implement separate command files together:
Task T034: Implement group provisioning in server/commands/directoryGroupProvisioner.ts
Task T036: Apply role precedence in server/commands/directoryProvisioner.ts
Task T037: Implement role reevaluation in server/commands/directoryRoleReevaluator.ts
```

### User Story 5

```text
After T041 completes, implement the endpoint and scheduled cleanup separately:
Task T043: Implement log filters/export in server/routes/api/directorySync/logs.ts
Task T045: Implement log retention in server/queues/tasks/directorySyncLogRetention.ts
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3 (US1) to deliver immediate offboarding, linked-workspace suspension, and the 14-day handover.
3. Validate US1 against its independent test criteria before expanding provisioning and management scope.

### Incremental Delivery

1. Complete Setup and Foundational work.
2. Deliver US1 offboarding and US2 account provisioning as the first security and onboarding increments.
3. Deliver US3 narrow management permissions and connection controls.
4. Deliver US4 profile, role, and group alignment.
5. Deliver US5 sync diagnostics and retention.
6. Complete Phase 8 cross-cutting checks before general availability.

## Notes

- Every implementation task is a checklist item with a sequential task ID; only story-phase items use a story label.
- `[P]` is reserved for independent work in separate files.
- Data-model constraint references identify the canonical field definition in `data-model.md`; tasks do not restate unchanged constraint values.
- Test implementation tasks are omitted because they were not explicitly requested in the feature specification.
