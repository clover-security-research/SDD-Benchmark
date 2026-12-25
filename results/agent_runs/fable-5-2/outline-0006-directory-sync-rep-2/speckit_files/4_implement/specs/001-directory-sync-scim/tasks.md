---

description: "Task list for Directory Sync (SCIM 2.0 provisioning)"
---

# Tasks: Directory Sync (SCIM 2.0 provisioning)

**Input**: Design documents from `/specs/001-directory-sync-scim/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan requires collocated tests for every new or changed file (plan.md "Project Structure", research R23), quickstart.md lists the test files to run, and the repository rules in `AGENTS.md` require specific verifications (row locks with separate transactions, reload-and-assert persistence, isolated files for `vi.mock`).

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Existing monorepo: `server/`, `app/`, `shared/` at the repository root (plan.md "Structure Decision").
- Tests are collocated `*.test.ts` files next to the code; run one file at a time with `yarn test <path>`. No new test directories.
- Migrations are generated with `yarn sequelize migration:create --name=<name>`; the file is `server/migrations/<timestamp>-<name>.js`.
- "R<n>" refers to a decision in research.md, "FR-<n>" and "US<n>-<m>" to spec.md requirements and acceptance scenarios.

## Decisions made while generating tasks

Nobody was available to answer questions, so these were decided here.

1. **Tests are included** (see **Tests** above).
2. **`GET /Users` (list and read) is built in US1, not US2.** US1's independent test and quickstart scenario 1 need an empty people-list request to succeed, and IdP connection tests call it. plan.md's delivery order lists Users read/list under US2; only these two read routes move.
3. **The role evaluator and `userRoleChanger` are built in US2** (US2-1 needs "the role determined by User Story 4"). US4 adds the group endpoints, mapping management and the workspace-wide re-evaluation.
4. **One file is added to plan.md's structure**: `server/routes/scim/scope.ts`, holding the workspace scope object, the team-scoped query helpers and the actor-less request context that plan.md "Security properties" and R6/R14 call for without naming a file.
5. **Title on the profile** is shown in `app/components/UserHoverCard.tsx`, the existing profile card; plan.md names no file for it.
6. **Welcome email scheduling is added in US7**, so US2 and US3 are complete without email, as their priorities require.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Shared enums, constants and the instance switch that every later phase imports. No new packages are added (plan.md "Primary Dependencies").

- [X] T001 [P] Add `AuthenticationType.DIRECTORY = "directory"` in `shared/types/auth.ts` (R14)
- [X] T002 [P] Add `PlanFeature.DirectorySync` in `shared/types/plans.ts` and confirm `shared/utils/PlanHelper.ts` includes it for Business and Enterprise (R17, FR-053)
- [X] T003 [P] Add `TeamPreference.DirectorySync` and its boolean entry in the team preferences type in `shared/types/team.ts`, per data-model.md `Team.preferences` (`directorySync` key); do not add it to `server/routes/api/teams/schema.ts`
- [X] T004 [P] Add the `DirectoryProvider` enum in `shared/types/user.ts` with the values defined in data-model.md "Shared types" for `DirectoryConnection.idp`
- [X] T005 [P] Add `DirectorySyncValidation` (maximum members per request, list page maximum, log download maximum) in `shared/validations.ts` with the values defined in data-model.md "Shared types", with JSDoc
- [X] T006 [P] Add the `DIRECTORY_SYNC_ENABLED` boolean (default true) with validation decorators and JSDoc in `server/env.ts` (R17)
- [X] T007 [P] Add the audit event names `directoryConnections.enable`, `directoryConnections.disable`, `directoryConnections.rotate_token`, `directoryConnections.update`, `users.grant_directory_manager`, `users.revoke_directory_manager`, `api_keys.reassign`, `oauthAuthentications.reassign` to `AUDIT_EVENTS` in `shared/utils/EventHelper.ts` (R14, FR-055)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, policies and event typing that every user story depends on.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Migrations (in the order of data-model.md "Migration order"; all additive and reversible)

- [X] T008 Generate `server/migrations/<timestamp>-add-directory-to-events-auth-type.js` adding the value defined in data-model.md for `events.authType`
- [X] T009 Generate `server/migrations/<timestamp>-create-directory-connections.js` creating `directory_connections` with the types, defaults, nullability, uniqueness and foreign keys defined in data-model.md for `DirectoryConnection.id`, `DirectoryConnection.teamId`, `DirectoryConnection.idp`, `DirectoryConnection.tokenHash`, `DirectoryConnection.tokenLast4`, `DirectoryConnection.tokenCreatedAt`, `DirectoryConnection.previousTokenHash`, `DirectoryConnection.previousTokenExpiresAt`, `DirectoryConnection.defaultRole`, `DirectoryConnection.lastRequestAt`, `DirectoryConnection.createdById`, `DirectoryConnection.createdAt`, `DirectoryConnection.updatedAt`
- [X] T010 Generate `server/migrations/<timestamp>-add-directory-connection-to-external-groups.js` applying the changes defined in data-model.md for `ExternalGroup.authenticationProviderId` and `ExternalGroup.directoryConnectionId`, including the exactly-one check constraint and the partial unique index listed there; existing rows must satisfy the constraint unchanged
- [X] T011 Generate `server/migrations/<timestamp>-create-directory-sync-tables.js` creating `directory_role_mappings`, `directory_group_members` and `directory_sync_logs` with the columns, foreign keys and indexes defined in data-model.md for `DirectoryRoleMapping.id`, `DirectoryRoleMapping.teamId`, `DirectoryRoleMapping.directoryConnectionId`, `DirectoryRoleMapping.externalGroupId`, `DirectoryRoleMapping.role`, `DirectoryRoleMapping.createdById`, `DirectoryRoleMapping.createdAt`, `DirectoryRoleMapping.updatedAt`; `DirectoryGroupMember.id`, `DirectoryGroupMember.teamId`, `DirectoryGroupMember.externalGroupId`, `DirectoryGroupMember.userId`, `DirectoryGroupMember.createdAt`; `DirectorySyncLog.id`, `DirectorySyncLog.teamId`, `DirectorySyncLog.directoryConnectionId`, `DirectorySyncLog.method`, `DirectorySyncLog.path`, `DirectorySyncLog.query`, `DirectorySyncLog.resourceType`, `DirectorySyncLog.status`, `DirectorySyncLog.durationMs`, `DirectorySyncLog.requestHeaders`, `DirectorySyncLog.requestBody`, `DirectorySyncLog.responseBody`, `DirectorySyncLog.identifiers`, `DirectorySyncLog.createdAt`
- [X] T012 Generate `server/migrations/<timestamp>-add-directory-columns-to-users.js` adding the columns defined in data-model.md for `User.externalId`, `User.directoryManagedAt`, `User.directoryRole`, `User.directorySuspendedAt`, `User.title`, `User.isDirectoryManager`
- [X] T013 Generate `server/migrations/<timestamp>-add-users-team-external-id-index.js` creating, concurrently and following the existing index migrations, the unique partial index defined in data-model.md for `User.externalId`
- [X] T014 Generate `server/migrations/<timestamp>-add-users-team-lower-email-index.js` creating concurrently the `(teamId, lower(email))` index defined in data-model.md "`users`" indexes (R16)
- [X] T015 Generate `server/migrations/<timestamp>-add-users-directory-suspended-index.js` creating concurrently the partial index defined in data-model.md for `User.directorySuspendedAt`; then run `yarn db:migrate` and a rollback of all eight migrations to confirm reversibility

### Models

- [X] T016 [P] Create the `DirectoryConnection` model in `server/models/DirectoryConnection.ts` with the fields defined in data-model.md for `DirectoryConnection.teamId`, `DirectoryConnection.idp`, `DirectoryConnection.tokenHash`, `DirectoryConnection.tokenLast4`, `DirectoryConnection.tokenCreatedAt`, `DirectoryConnection.previousTokenHash`, `DirectoryConnection.previousTokenExpiresAt`, `DirectoryConnection.defaultRole`, `DirectoryConnection.lastRequestAt`, `DirectoryConnection.createdById`; exclude both hashes from changesets and event data, and add an `idpName` getter for the "Managed by …" / "Suspended by …" labels (FR-048)
- [X] T017 [P] Create the `DirectoryRoleMapping` model in `server/models/DirectoryRoleMapping.ts` with the fields and the validation rules defined in data-model.md for `DirectoryRoleMapping.teamId`, `DirectoryRoleMapping.directoryConnectionId`, `DirectoryRoleMapping.externalGroupId`, `DirectoryRoleMapping.role`, `DirectoryRoleMapping.createdById`
- [X] T018 [P] Create the `DirectoryGroupMember` model in `server/models/DirectoryGroupMember.ts` with the fields defined in data-model.md for `DirectoryGroupMember.teamId`, `DirectoryGroupMember.externalGroupId`, `DirectoryGroupMember.userId`, `DirectoryGroupMember.createdAt` (R9)
- [X] T019 [P] Create the insert-only `DirectorySyncLog` model in `server/models/DirectorySyncLog.ts` with the fields defined in data-model.md for `DirectorySyncLog.teamId`, `DirectorySyncLog.directoryConnectionId`, `DirectorySyncLog.method`, `DirectorySyncLog.path`, `DirectorySyncLog.query`, `DirectorySyncLog.resourceType`, `DirectorySyncLog.status`, `DirectorySyncLog.durationMs`, `DirectorySyncLog.requestHeaders`, `DirectorySyncLog.requestBody`, `DirectorySyncLog.responseBody`, `DirectorySyncLog.identifiers`, `DirectorySyncLog.createdAt`
- [X] T020 [P] Extend `server/models/ExternalGroup.ts` per data-model.md `ExternalGroup.authenticationProviderId` and `ExternalGroup.directoryConnectionId`, with the `DirectoryConnection` association
- [X] T021 Extend `server/models/User.ts` with the columns defined in data-model.md for `User.externalId`, `User.directoryManagedAt`, `User.directoryRole`, `User.directorySuspendedAt`, `User.title`, `User.isDirectoryManager`, plus the derived getters `isDirectoryManaged` and `isSuspendedByDirectory` and the invariants listed in data-model.md "`users`" (requires the team to be loaded for `isDirectoryManaged`; fail closed when it is not)
- [X] T022 Register the four new models and their associations in `server/models/index.ts` and the association usage in `server/models/Group.ts` (depends on T016–T021)
- [X] T023 Add `buildDirectoryConnection`, `buildDirectoryRoleMapping`, `buildDirectoryGroupMember`, `buildDirectorySyncLog` and a directory-group builder (Group plus ExternalGroup linked to a connection) to `server/test/factories.ts`

### Policies, events and availability

- [X] T024 Add `isDirectorySyncAvailable(team)`, an "is on" helper reading `TeamPreference.DirectorySync`, and `isDirectoryGroup(group)` (throws when `externalGroups` is not loaded) with JSDoc in `server/policies/utils.ts` (R8, R17)
- [X] T025 [P] Write failing policy tests in `server/policies/directorySync.test.ts` for the four abilities in contracts/management-api.md "Abilities": admin, directory manager, plain member, guest manager, suspended manager, feature off, instance switch off, other team
- [X] T026 Create `server/policies/directorySync.ts` with `toggleDirectorySync`, `manageDirectorySync`, `grantDirectoryManager`, `reassignHandover` on `Team` (R18) and register it in `server/policies/index.ts` so the abilities are exposed through team policies (depends on T024)
- [X] T027 Change user and group event types to `actorId: string | null` and add the new event names and payloads in `server/types.ts` (R14), then fix every resulting compile error in processors and tasks consuming `users.*` and `groups.*` events, including `server/queues/tasks/GroupUserNotificationsTask.ts`, `server/queues/processors/WebsocketsProcessor.ts` and `plugins/webhooks/server/processors/WebhookProcessor.ts`
- [X] T028 In `server/models/base/Model.ts`, stop `insertEvent` from falling back to the created user as actor when the context's auth type is `AuthenticationType.DIRECTORY`, with a test in `server/models/base/Model.test.ts` (F6, R14)
- [X] T029 [P] Add null-actor tests feeding directory-attributed `users.*` and `groups.*` events through `server/queues/tasks/GroupUserNotificationsTask.test.ts`, `server/queues/processors/WebsocketsProcessor.test.ts` and `plugins/webhooks/server/processors/WebhookProcessor.test.ts` (plan.md "Risks")

**Checkpoint**: `yarn tsc` passes; `yarn test server/policies/directorySync.test.ts` passes. User story work can begin.

---

## Phase 3: User Story 1 - Connect a directory (Priority: P1) 🎯 MVP

**Goal**: An admin turns Directory Sync on; an admin or directory manager generates a token; the IdP's connection test succeeds against `/scim/v2`; unauthenticated requests are refused; the Overview tab shows connection status.

**Independent Test**: Turn the feature on, generate a token, and call `GET /scim/v2/ServiceProviderConfig` and `GET /scim/v2/Users?filter=userName eq "nobody@example.com"` with it: both return `200`. The same requests with no token or a wrong token return `401` in SCIM error format (quickstart.md scenarios 1 and 7).

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T030 [P] [US1] Tests in `server/commands/directoryTokenRotator.test.ts`: generate, rotate with one-hour overlap, "end previous now", revoke; plaintext returned once and never present in the reloaded row, changeset or event data (FR-049, FR-050)
- [X] T031 [P] [US1] Tests in `server/routes/api/directorySync/directorySync.test.ts` for `enable`, `disable`, `info`, `update`, `rotateToken` per contracts/management-api.md: abilities, API key and OAuth token refused, hashes never presented, disable clears both hashes, audit events written, other workspace unaffected
- [X] T032 [P] [US1] Tests in `server/routes/scim/middlewares/scimAuthentication.test.ts`: missing, malformed, unknown, revoked, expired-previous and API-key/JWT credentials return `401` with no workspace read; previous token valid until expiry; feature off, team suspended and instance switch; per-address failure throttle returns `429` before any database lookup while a recently valid token from the same address still succeeds (R4)
- [X] T033 [P] [US1] Tests in `server/routes/scim/middlewares/scimRateLimiter.test.ts`: the 51st request in one second for a connection returns `429` with `Retry-After`; another connection is unaffected (FR-008)
- [X] T034 [P] [US1] Tests in `server/utils/DirectorySyncRedactor.test.ts`: `authorization`, `proxy-authorization`, `cookie`, `set-cookie` and token/secret/key headers and `password` keys at any depth (any letter case, inside PATCH `value`, and `path: "password"`) become `"[REDACTED]"`; every other value is unchanged; identifier extraction follows R15 limits
- [X] T035 [P] [US1] Tests in `server/routes/scim/middlewares/scimLogger.test.ts`: one `DirectorySyncLog` row per authenticated request written after the response, none for `401`, a failed insert does not change the response, and `DirectoryConnection.lastRequestAt` advances (FR-039, FR-044)
- [X] T036 [P] [US1] Tests in `server/routes/scim/filter.test.ts`: each supported User and Group filter in contracts/scim-api.md parses (attribute and operator case-insensitive); every other expression is `invalidFilter` (FR-002)
- [X] T037 [P] [US1] Tests in `server/routes/scim/discovery.test.ts` and `server/routes/scim/users.test.ts` (read part): discovery documents match contracts/scim-api.md "Discovery"; `GET /Users` paging (`startIndex`, `count`, `count=0`, maximum from `DirectorySyncValidation`), filters, `attributes`/`excludedAttributes`; `GET /Users/{id}` returns `404` for a non-UUID id; responses are `application/scim+json`; `404` on every path when `DIRECTORY_SYNC_ENABLED` is false

### Implementation for User Story 1

- [X] T038 [US1] Implement `server/commands/directoryTokenRotator.ts` (generate / rotate / revoke) writing `DirectoryConnection.tokenHash`, `DirectoryConnection.tokenLast4`, `DirectoryConnection.tokenCreatedAt`, `DirectoryConnection.previousTokenHash`, `DirectoryConnection.previousTokenExpiresAt` per the token lifecycle in data-model.md, with the `ol_scim_` format and hashing of R3, under a `NO_KEY_UPDATE` row lock on the connection
- [X] T039 [P] [US1] Create `server/presenters/directoryConnection.ts` producing the "Connection presentation" in contracts/management-api.md (never the hashes) and export it from `server/presenters/index.ts`
- [X] T040 [US1] Create zod schemas for `enable`, `disable`, `info`, `update`, `rotateToken` in `server/routes/api/directorySync/schema.ts`, validating `idp` against data-model.md `DirectoryConnection.idp` and `defaultRole` against data-model.md `DirectoryConnection.defaultRole`
- [X] T041 [US1] Implement `directorySync.enable`, `directorySync.disable`, `directorySync.info`, `directorySync.update` and `directorySync.rotateToken` in `server/routes/api/directorySync/directorySync.ts` with `server/routes/api/directorySync/index.ts`: `AuthenticationType.APP` only, abilities from contracts/management-api.md, one transaction each; disable takes the row lock that conflicts with in-flight provisioning writes and applies the "turned off" rule in data-model.md `DirectoryConnection` "Rules"; overview counts (FR-052); `rateLimiter` on `rotateToken`; audit events with no token material
- [X] T042 [US1] Register the directorySync router in `server/routes/api/index.ts` and add a test to `server/routes/api/teams/teams.test.ts` that `teams.update` rejects the `directorySync` preference (F15)
- [X] T043 [P] [US1] Create SCIM error helpers (schema URN, `status`, `scimType`, `detail`) in `server/routes/scim/errors.ts` covering every row of the error table in contracts/scim-api.md
- [X] T044 [P] [US1] Implement `server/routes/scim/middlewares/scimErrorHandler.ts` mapping validation, not-found, conflict, last-admin (`User.checkRoleChange`) and unexpected errors to the SCIM error format without internal detail (FR-006, F13)
- [X] T045 [US1] Create `server/routes/scim/scope.ts`: the scope object (`connection`, `teamId`), team-scoped finders for users and groups that validate UUIDs before querying (R6), the actor-less `AuthenticationType.DIRECTORY` request context with `{ directoryConnectionId }` event data (R14), and a helper that takes `FOR SHARE` on the connection row and rechecks the feature is on inside a transaction (R7)
- [X] T046 [US1] Implement `server/routes/scim/middlewares/scimAuthentication.ts` per R4 items 1–2 using `Redis.ephemeralClient` for the failure limiter and the recently-valid hash set; emit `scim.auth.failed` (R22)
- [X] T047 [P] [US1] Implement `server/routes/scim/middlewares/scimRateLimiter.ts` per R4 item 3 with `Redis.ephemeralClient`; emit `scim.rate_limited`
- [X] T048 [P] [US1] Implement `server/utils/DirectorySyncRedactor.ts` (header and body redaction, identifier extraction) per R15
- [X] T049 [US1] Implement `server/routes/scim/middlewares/scimLogger.ts`: capture request and response, redact with `DirectorySyncRedactor`, insert a `DirectorySyncLog` row un-awaited after the response with the values defined in data-model.md for `DirectorySyncLog.method`, `DirectorySyncLog.path`, `DirectorySyncLog.query`, `DirectorySyncLog.resourceType`, `DirectorySyncLog.status`, `DirectorySyncLog.durationMs`, `DirectorySyncLog.requestHeaders`, `DirectorySyncLog.requestBody`, `DirectorySyncLog.responseBody`, `DirectorySyncLog.identifiers`; throttle the `DirectoryConnection.lastRequestAt` update; emit `scim.request`, `scim.request.duration`, `scim.log.write_failed`; application logs carry only the fields allowed by R22
- [X] T050 [P] [US1] Implement the allow-list filter parser in `server/routes/scim/filter.ts` (R5)
- [X] T051 [P] [US1] Implement the SCIM `User` resource, `ListResponse` and `attributes`/`excludedAttributes` projection in `server/routes/scim/presenters.ts` per contracts/scim-api.md "Users → Resource"
- [X] T052 [P] [US1] Implement `server/routes/scim/discovery.ts` (`ServiceProviderConfig`, `ResourceTypes`, `Schemas`) per contracts/scim-api.md "Discovery"
- [X] T053 [US1] Implement `GET /Users` and `GET /Users/{id}` in `server/routes/scim/users.ts` using the scope finders, filter parser and presenters; list every non-deleted account of the workspace only
- [X] T054 [US1] Assemble the Koa app in `server/routes/scim/index.ts` in the middleware order of plan.md "Request path for provisioning" (instance switch → 1 MB body parser for `application/scim+json` and `application/json` → error handler → authentication → rate limiter → logger → routes)
- [X] T055 [US1] Mount the app at `/scim/v2` before CSRF and CSP middleware in `server/services/web.ts`, and make the default limiter skip paths under `/scim/` in `server/middlewares/rateLimiter.ts` (R2, R4 item 4)
- [X] T056 [P] [US1] Create the client model `app/models/DirectoryConnection.ts` and store `app/stores/DirectoryConnectionsStore.ts` (info, enable, disable, update, rotateToken; fetch deduplication with `CoalescedFetch`), and register the store in `app/stores/RootStore.ts`
- [X] T057 [US1] Add the "Directory sync" switch with a confirmation when turning off to `app/scenes/Settings/Authentication.tsx`, shown only with the `toggleDirectorySync` ability
- [X] T058 [US1] Add the **Directory sync** entry to `app/hooks/useSettingsConfig.ts`, visible only with the `manageDirectorySync` ability, and create the tabbed scene `app/scenes/Settings/DirectorySync/index.tsx`
- [X] T059 [P] [US1] Create `app/scenes/Settings/DirectorySync/Overview.tsx` showing people provisioned, groups, last request time and errors in the last 24 hours (US1-7)
- [X] T060 [P] [US1] Create `app/scenes/Settings/DirectorySync/Setup.tsx` (IdP preset, base URL with **Copy**, per-IdP help text, **Generate token**) and `app/scenes/Settings/components/TokenDialog.tsx` (one-time token display with **Copy**, "End the previous token now" option) per contracts/management-api.md "UI contract"

**Checkpoint**: quickstart.md scenarios 1 and 7 pass; `yarn test server/routes/scim` and `yarn test server/routes/api/directorySync` pass.

---

## Phase 4: User Story 2 - A joiner is ready on day one (Priority: P1)

**Goal**: The IdP creates, links and updates people; managed fields are read-only in Outline.

**Independent Test**: `POST /scim/v2/Users` for a new email creates one account with the expected role; for an existing member's email it returns the existing `id`, creates no account and marks it directory-managed (quickstart.md scenario 2 without the email steps).

### Tests for User Story 2 ⚠️

- [X] T061 [P] [US2] Tests in `server/routes/scim/patch.test.ts` for every User path and operation in contracts/scim-api.md "Supported PATCH operations", the path-less object form, string booleans, `password` dropped, and `invalidPath` for anything else
- [X] T062 [P] [US2] Tests in `server/commands/directoryRoleEvaluator.test.ts`: explicit role wins; highest mapped role; default role; "explicit then none"; Guest constraints for explicit, mapped and default roles (R10)
- [X] T063 [P] [US2] Tests in `server/commands/directoryUserProvisioner.test.ts`: create; link by case-insensitive email; link keeps an admin-made suspension; `externalId` conflict; email-change conflict; `userName` ≠ primary email rejected with nothing changed; name derivation order; two concurrent creates for one email yield one account; with separate transactions, the user row lock is `NO_KEY_UPDATE` (a foreign-key insert referencing the user is not blocked, a competing writer waits); reload models to assert persistence
- [X] T064 [P] [US2] Extend `server/routes/scim/users.test.ts` with `POST`, `PUT`, `PATCH`: `201` with `Location` for create and link, update-before-create links, IdP quirk fixtures for Okta, Entra ID, JumpCloud and OneLogin (FR-007), request rejected once the feature is turned off mid-request, `password` absent from the database, response and log
- [X] T065 [P] [US2] Tests for managed-person refusals in `server/policies/user.test.ts` and `server/routes/api/users/users.test.ts`: `users.update` name and `users.updateEmail` (request and confirm) refused for admins and for the person while the feature is on, allowed once off; new presenter fields visible only to admins and directory managers
- [X] T066 [P] [US2] Extend `server/commands/userProvisioner.test.ts`: SSO sign-in does not overwrite name or email of a directory-managed person, and a provisioned person's first SSO sign-in links to the existing account (US2-6, F10)

### Implementation for User Story 2

- [X] T067 [P] [US2] Add SCIM User request schemas with boolean and email coercion in `server/routes/scim/schema.ts`, applying the rules in data-model.md "Validation rules by requirement" for `User.email` (`userName` equals primary email), and the limits defined in data-model.md for `User.externalId`, `User.title` and `User.directoryRole` (R5)
- [X] T068 [P] [US2] Implement the allow-list PATCH interpreter for User paths in `server/routes/scim/patch.ts`, applying all operations to an in-memory copy before validation (R5)
- [X] T069 [P] [US2] Extract `server/commands/userRoleChanger.ts` from the `users.update_role` route (role change, guest clean-up of `GroupUser` rows, events) with `server/commands/userRoleChanger.test.ts`, and call it from `server/routes/api/users/users.ts` with unchanged behavior (R10)
- [X] T070 [US2] Implement `server/commands/directoryRoleEvaluator.ts` (explicit `User.directoryRole` → highest `DirectoryRoleMapping.role` among the person's `DirectoryGroupMember` rows → `DirectoryConnection.defaultRole`, each as defined in data-model.md), applying changes through `userRoleChanger` (R10)
- [X] T071 [US2] Implement create, link and update in `server/commands/directoryUserProvisioner.ts` per R7 and R21: advisory lock from `server/storage/LockHelper.ts` on the lowercased email, link sets `User.externalId` and `User.directoryManagedAt` per data-model.md, uniqueness rules from data-model.md "Validation rules by requirement", `User.title` and `User.directoryRole` per data-model.md, name derivation, photo handed to `UploadUserAvatarTask` from `afterCommit` non-fatally, role evaluation in the same transaction, events with the directory context
- [X] T072 [US2] Implement `POST /Users`, `PUT /Users/{id}` and `PATCH /Users/{id}` in `server/routes/scim/users.ts`: one transaction per request using the `FOR SHARE` connection check from `server/routes/scim/scope.ts`, responses built from the reloaded final state (FR-009)
- [X] T073 [US2] Deny name and email updates of directory-managed people while the feature is on, including self-service, in `server/policies/user.ts`, and enforce it in `users.update` and `users.updateEmail` in `server/routes/api/users/users.ts` (FR-018)
- [X] T074 [P] [US2] Skip name and email overwrite for directory-managed accounts in `server/commands/userProvisioner.ts` (F10)
- [X] T075 [P] [US2] Add `title` for everyone and `isDirectoryManaged`, `suspendedByDirectoryAt`, `isDirectoryManager` for admins and directory managers to `server/presenters/user.ts`
- [X] T076 [P] [US2] Add `title`, `isDirectoryManaged`, `suspendedByDirectoryAt`, `isDirectoryManager` to `app/models/User.ts`, mirroring the derived state in data-model.md "`users`"
- [X] T077 [P] [US2] Create `app/scenes/Settings/components/ManagedBadge.tsx` rendering "Managed by <IdP>" from the connection's `idpName`
- [X] T078 [US2] Show the badge and make name, email and role controls read-only for managed people in `app/scenes/Settings/components/UsersTable.tsx`, `app/components/UserDialogs.tsx` and `app/hooks/useUserMenuActions.tsx` (US2-5)
- [X] T079 [P] [US2] Make name and email read-only for a directory-managed person on their own `app/scenes/Settings/Profile.tsx`, and show the title in `app/components/UserHoverCard.tsx` (FR-013, FR-018)

**Checkpoint**: quickstart.md scenario 2 steps 1, 2, 4, 5, 6 pass.

---

## Phase 5: User Story 3 - A leaver is out in one step (Priority: P1)

**Goal**: Deactivation through the directory suspends the account and ends every form of access; reactivation lifts only directory-made suspensions.

**Independent Test**: For an active person with a web session, an open collaborative session, an API key and an authorized app, `PATCH active=false` and confirm each is refused within 60 seconds (quickstart.md scenario 3).

### Tests for User Story 3 ⚠️

- [X] T080 [P] [US3] Extend `server/commands/directoryUserProvisioner.test.ts` with the suspension state diagram in data-model.md "`users`": directory deactivate and activate, admin-suspended person unchanged in both directions, `jwtSecret` rotated, `users.suspend` / `users.activate` events emitted with a null actor, invariants of `User.directorySuspendedAt` hold after reload
- [X] T081 [P] [US3] Extend `server/routes/scim/users.test.ts`: deactivation by `PATCH` (boolean and `"False"`), by `PUT` and by `DELETE` (`204`, account and documents remain, later `GET` shows `active: false`); last admin returns `409` and stays active with the entry in the sync log; an existing session JWT and API key of the person are refused afterwards
- [X] T082 [P] [US3] Tests in `server/queues/processors/UserSuspendedProcessor.test.ts` (OAuth authentications kept for a directory suspension, destroyed for an admin suspension) and `server/utils/oauth/OAuthInterface.test.ts` (refresh and token lookup refuse a suspended user) (R12)
- [X] T083 [P] [US3] Extend `server/routes/api/users/users.test.ts`: `users.activate` refused for a directory-suspended person while the feature is on; allowed once off and clears `directorySuspendedAt`

### Implementation for User Story 3

- [X] T084 [US3] Add deactivate and reactivate to `server/commands/directoryUserProvisioner.ts` per R11 and R12, maintaining the invariants in data-model.md for `User.directorySuspendedAt`, rotating `jwtSecret` in the same transaction, and recording `scim.deactivation.duration` (R22)
- [X] T085 [US3] Wire `active` handling for `PUT` and `PATCH` and implement `DELETE /Users/{id}` in `server/routes/scim/users.ts`; an absent `active` on `PUT` is treated as `true`
- [X] T086 [P] [US3] Skip users whose `directorySuspendedAt` is set in `server/queues/processors/UserSuspendedProcessor.ts` (F3)
- [X] T087 [P] [US3] Refuse suspended users on refresh and token lookup in `server/utils/oauth/OAuthInterface.ts` (F4)
- [X] T088 [US3] Deny `activate` for directory-suspended people while the feature is on in `server/policies/user.ts`, and clear `User.directorySuspendedAt` when an admin activates in `users.activate` in `server/routes/api/users/users.ts`
- [X] T089 [US3] Show "Suspended by <IdP>" with the time in `app/scenes/Settings/components/UsersTable.tsx` and hide the activate action for those people in `app/hooks/useUserMenuActions.tsx` while the feature is on

**Checkpoint**: quickstart.md scenario 3 passes (step 7's email arrives with US7). All P1 stories are functional.

---

## Phase 6: User Story 4 - Groups and roles come from the directory (Priority: P2)

**Goal**: Pushed groups become read-only Outline groups; roles follow explicit attribute, mapping, then default; mapping changes re-evaluate everyone within a minute.

**Independent Test**: Push a group with two members, map it to Admin, and confirm both are Admins; remove one and confirm they fall back to the default role (quickstart.md scenario 4).

### Tests for User Story 4 ⚠️

- [X] T090 [P] [US4] Tests in `server/commands/directoryGroupSyncer.test.ts`: create with members, rename, add/remove/replace members, no-ops, guests get a `DirectoryGroupMember` row but no `GroupUser` row, name too long and name clash with a hand-made group rejected without taking it over, member from another workspace rejected, more than the `DirectorySyncValidation` member maximum rejected, 1,000 members applied all-or-nothing, delete removes group, mappings and re-evaluates, per-item events
- [X] T091 [P] [US4] Tests in `server/routes/scim/groups.test.ts` for every operation, filter and PATCH path in contracts/scim-api.md "Groups", `excludedAttributes=members`, hand-made and SSO-synced groups invisible (`404`), and `409` for the whole request when a re-evaluation would remove the last admin
- [X] T092 [P] [US4] Tests in `server/queues/tasks/DirectoryRoleReevaluationTask.test.ts`: every managed person re-evaluated, a last-admin refusal skips only that person, unmanaged people untouched
- [X] T093 [P] [US4] Extend `server/routes/api/directorySync/directorySync.test.ts` for `mappings.list|create|update|delete` and the `defaultRole` change: abilities, group must be a directory group of the same workspace, Guest entitlement rule, re-evaluation scheduled after commit, a scheduling failure does not fail the request
- [X] T094 [P] [US4] Tests for directory-group refusals in `server/policies/group.test.ts` and `server/routes/api/groups/groups.test.ts` (`groups.update`, `groups.delete`, `groups.add_user`, `groups.remove_user` refused while on, allowed once off), and in `server/commands/groupsSyncer.test.ts` that sign-in group sync leaves directory groups alone (FR-025)
- [X] T095 [P] [US4] Extend `server/routes/api/users/users.test.ts` and `server/policies/user.test.ts`: `users.update_role` refused for a managed person while the feature is on (FR-023)

### Implementation for User Story 4

- [X] T096 [P] [US4] Add SCIM Group request schemas to `server/routes/scim/schema.ts` applying the group rules in data-model.md "Validation rules by requirement" (name limit, member maximum from `DirectorySyncValidation`)
- [X] T097 [P] [US4] Add Group paths to the PATCH interpreter in `server/routes/scim/patch.ts` per contracts/scim-api.md "Groups → Supported PATCH paths"
- [X] T098 [P] [US4] Add the SCIM `Group` resource and the User `groups` attribute (read from `DirectoryGroupMember`) to `server/routes/scim/presenters.ts`
- [X] T099 [US4] Implement `server/commands/directoryGroupSyncer.ts` (create, update, members, delete) per R8 and R9: `ExternalGroup.directoryConnectionId` link per data-model.md, `DirectoryGroupMember.externalGroupId` / `DirectoryGroupMember.userId` rows per data-model.md with the user verified in the same team, derived `GroupUser` rows created and destroyed per item with request context, name rules in the command, role re-evaluation of every touched member in the same transaction (FR-022, FR-026, FR-027)
- [X] T100 [US4] Implement `server/routes/scim/groups.ts` (`GET` one and list, `POST`, `PUT`, `PATCH`, `DELETE`) restricted to groups of this connection, and register it in `server/routes/scim/index.ts`
- [X] T101 [P] [US4] Implement `server/queues/tasks/DirectoryRoleReevaluationTask.ts`: batches, one savepoint per person, last-admin refusals logged and skipped (R10, FR-021)
- [X] T102 [P] [US4] Create `server/presenters/directoryRoleMapping.ts` (mapping with the group's id and display name) and export it from `server/presenters/index.ts`
- [X] T103 [US4] Add `directorySync.mappings.list|create|update|delete` to `server/routes/api/directorySync/directorySync.ts` and `server/routes/api/directorySync/schema.ts`, validating `role` against data-model.md `DirectoryRoleMapping.role` and the group against data-model.md `DirectoryRoleMapping.externalGroupId`; schedule `DirectoryRoleReevaluationTask` from `afterCommit` non-fatally for mapping changes and for a `defaultRole` change in `directorySync.update`; audit `directoryConnections.update`
- [X] T104 [US4] Deny `update`, `delete` and membership changes for directory groups while the feature is on in `server/policies/group.ts` using `isDirectoryGroup`, and load `externalGroups` wherever `server/routes/api/groups/groups.ts` authorizes those actions
- [X] T105 [US4] Deny `promote` / `demote` of directory-managed people while the feature is on in `server/policies/user.ts` and enforce it in `users.update_role` in `server/routes/api/users/users.ts`
- [X] T106 [P] [US4] Create `app/models/DirectoryRoleMapping.ts` and `app/stores/DirectoryRoleMappingsStore.ts`, registered in `app/stores/RootStore.ts`
- [X] T107 [US4] Create `app/scenes/Settings/DirectorySync/Roles.tsx` (default role selector, group → role mapping list with add, change and remove) and add the tab in `app/scenes/Settings/DirectorySync/index.tsx`
- [X] T108 [P] [US4] Make rename, delete and member controls unavailable for directory groups in `app/scenes/Settings/Groups.tsx`, `app/scenes/Settings/GroupMembers.tsx` and `app/menus/GroupMenu.tsx` (US4-3)

**Checkpoint**: quickstart.md scenario 4 passes.

---

## Phase 7: User Story 5 - IT runs Directory Sync without being admins (Priority: P2)

**Goal**: An admin delegates Directory Sync to a member who gains nothing else.

**Independent Test**: Grant the permission to a member; they can rotate the token, edit mapping and read the connection, and every other admin-only route is still refused (quickstart.md scenario 5).

### Tests for User Story 5 ⚠️

- [X] T109 [P] [US5] Extend `server/routes/api/users/users.test.ts` for `users.grantDirectoryManager` and `users.revokeDirectoryManager`: admin only, app session only, target must be an active non-guest of the same workspace, audit events, flag cleared when the person becomes a guest (reload to verify)
- [X] T110 [P] [US5] Add a permission matrix to `server/routes/api/directorySync/directorySync.test.ts`: a directory manager succeeds on every `manageDirectorySync` route and is refused on `enable`, `disable`, grant/revoke, handover and a representative set of admin-only routes (`teams.update`, `authenticationProviders.update`, `users.suspend`, `users.update_role`, `users.invite`); refused after revocation, after suspension, and for another workspace (US5-3 to US5-6, SC-008)

### Implementation for User Story 5

- [X] T111 [US5] Add `users.grantDirectoryManager` and `users.revokeDirectoryManager` to `server/routes/api/users/users.ts` and `server/routes/api/users/schema.ts`, setting `User.isDirectoryManager` per data-model.md, `AuthenticationType.APP` only, with the audit events from T007
- [X] T112 [US5] Clear `User.isDirectoryManager` when a role becomes Guest in `server/commands/userRoleChanger.ts`, per the invariant in data-model.md "`users`"
- [X] T113 [P] [US5] Add "Allow managing directory sync" and its removal to `app/actions/definitions/users.tsx` and `app/hooks/useUserMenuActions.tsx`, shown only with the `grantDirectoryManager` ability for active non-guest members
- [X] T114 [US5] Verify in `app/hooks/useSettingsConfig.ts` and `app/scenes/Settings/DirectorySync/index.tsx` that a directory manager sees only **Directory sync** (no Handover tab, no on/off switch) and add the missing guards

**Checkpoint**: quickstart.md scenario 5 passes.

---

## Phase 8: User Story 6 - Troubleshoot a failed sync (Priority: P2)

**Goal**: Admins and directory managers browse, filter and download the redacted request/response log.

**Independent Test**: Send one valid and one invalid request; both appear with method, path, status, duration, request and response; filtering by `4xx` shows only the invalid one; the download holds the same entries (quickstart.md scenario 6).

### Tests for User Story 6 ⚠️

- [X] T115 [P] [US6] Extend `server/routes/api/directorySync/directorySync.test.ts` for `logs.list`, `logs.info`, `logs.export`: each filter alone and combined (intersection, not overwrite), exact case-insensitive email / external-identifier search, entries older than 30 days never returned, export equals the filtered `logs.info` shapes with the `truncated` flag at the `DirectorySyncValidation` maximum, plain members refused, other workspace's entries never returned
- [X] T116 [P] [US6] Tests in `server/queues/tasks/CleanupDirectorySyncLogsTask.test.ts`: rows older than 30 days deleted, newer rows kept
- [X] T117 [P] [US6] Add an end-to-end redaction test to `server/routes/scim/users.test.ts`: after a `POST /Users` carrying `"password"`, no stored `DirectorySyncLog` column contains the token or the password (SC-007, quickstart.md scenario 6 step 5)

### Implementation for User Story 6

- [X] T118 [P] [US6] Create `server/presenters/directorySyncLog.ts` with the list shape (no bodies) and the detail shape from contracts/management-api.md "Entry presentation" (never `DirectorySyncLog.identifiers`), exported from `server/presenters/index.ts`
- [X] T119 [US6] Add a shared filtered-query builder as a static method on `server/models/DirectorySyncLog.ts`: team scope, 30-day bound, status class, method, `DirectorySyncLog.resourceType` values per data-model.md, identifier match on `DirectorySyncLog.identifiers`, combined with `Op.and`
- [X] T120 [US6] Add `directorySync.logs.list`, `directorySync.logs.info` and `directorySync.logs.export` to `server/routes/api/directorySync/directorySync.ts` and `server/routes/api/directorySync/schema.ts`, all using the builder from T119 and the presenter from T118; `rateLimiter` on export (FR-041, FR-042)
- [X] T121 [P] [US6] Implement the daily partitioned `server/queues/tasks/CleanupDirectorySyncLogsTask.ts` following `server/queues/tasks/CleanupDeletedTeamsTask.ts` (FR-043)
- [X] T122 [P] [US6] Create `app/models/DirectorySyncLog.ts` and `app/stores/DirectorySyncLogsStore.ts` (paginated list, info, export), registered in `app/stores/RootStore.ts`
- [X] T123 [US6] Create `app/scenes/Settings/components/DirectoryLogTable.tsx` and `app/scenes/Settings/DirectorySync/Log.tsx` (status, method, resource type and search filters, entry detail, **Download**) and add the tab in `app/scenes/Settings/DirectorySync/index.tsx`

**Checkpoint**: quickstart.md scenario 6 passes.

---

## Phase 9: User Story 7 - Welcome email that gets people in (Priority: P3)

**Goal**: Created and reactivated people receive a **Get started** link that signs them in for 7 days; email changes send the variant to the new address only.

**Independent Test**: Provision a person, open the link in two browsers within 7 days (both signed in on home), and confirm it is refused after 7 days and after suspension.

### Tests for User Story 7 ⚠️

- [X] T124 [P] [US7] Tests in `server/routes/auth/directory.test.ts` for every row of contracts/management-api.md "Get started link": valid and reused link signs in the one account and records `users.signin` with service `directory`; refused when older than 7 days, wrong type or signature, issued for a previous email, account suspended (secret rotated), account unmanaged, feature off; works when email sign-in is disabled for the workspace; rate limited
- [X] T125 [P] [US7] Tests in `server/emails/templates/DirectoryWelcomeEmail.test.ts` exercising the template's send path: `beforeSend` returns false and the mailer is not called for a suspended, deleted, unmanaged or re-addressed recipient; `emailChanged` variant heading and subject
- [X] T126 [P] [US7] Extend `server/commands/directoryUserProvisioner.test.ts`: email scheduled after commit on create and on directory reactivation, not on link; `emailChanged` variant to the new address only; a scheduling failure does not fail the request (FR-029, FR-033, FR-034)

### Implementation for User Story 7

- [X] T127 [US7] Add `getDirectorySigninToken()` to `server/models/User.ts` and `getUserForDirectorySigninToken` to `server/utils/jwt.ts` per R13 (type `directory-signin`, `createdAt`, hash of the addressed email, 7-day maximum age)
- [X] T128 [US7] Implement `GET|POST /auth/directory.callback` in `server/routes/auth/directory.ts` with the checks of R13, the client-side `follow` redirect used by `plugins/email/server/auth/email.ts`, `rateLimiter`, and `signIn(ctx, "directory", …)`; register it in `server/routes/auth/index.ts`
- [X] T129 [P] [US7] Create `server/emails/templates/DirectoryWelcomeEmail.tsx` with the `welcome` and `emailChanged` variants and the `beforeSend` recheck of R19
- [X] T130 [US7] Schedule `DirectoryWelcomeEmail` from `afterCommit`, non-fatally, on create, directory reactivation and email change in `server/commands/directoryUserProvisioner.ts`

**Checkpoint**: quickstart.md scenario 2 step 3 and scenario 3 step 7 pass.

---

## Phase 10: User Story 8 - Hand over a leaver's integrations (Priority: P3)

**Goal**: Admins are told which keys and authorizations stopped and can reassign each for 14 days.

**Independent Test**: Deactivate a person who owns an API key; the key is refused, appears in the admins' daily email, and works again once reassigned to an active member (quickstart.md scenario 9).

### Tests for User Story 8 ⚠️

- [X] T131 [P] [US8] Tests in `server/commands/handoverReassigner.test.ts`: API key and OAuth grant (every row of the `grantId`) move to the target and authenticate again with the target's permissions; refused for a suspended target, a target in another workspace, a target not allowed to hold an API key, and after 14 days; audit event carries previous and new owner; reload to verify
- [X] T132 [P] [US8] Extend `server/routes/api/directorySync/directorySync.test.ts` for `handover.list` and `handover.reassign`: admin only (directory manager refused), app session only, items of a reactivated person drop out, items older than 14 days absent
- [X] T133 [P] [US8] Tests in `server/queues/tasks/DirectoryHandoverSummaryTask.test.ts` (one email per active admin when items exist, none when empty, none after 14 days) and `server/queues/tasks/CleanupDirectoryHandoverTask.test.ts` (OAuth authentications destroyed after 14 days for people still suspended, API keys untouched, reactivated people untouched)

### Implementation for User Story 8

- [X] T134 [P] [US8] Create `server/presenters/handoverItem.ts` with the item shape from contracts/management-api.md "Handover", exported from `server/presenters/index.ts`
- [X] T135 [US8] Implement `server/commands/handoverReassigner.ts` per R20: computed item lookup from `User.directorySuspendedAt` within 14 days, target checks, `userId` update, audit events `api_keys.reassign` / `oauthAuthentications.reassign`
- [X] T136 [US8] Add `directorySync.handover.list` and `directorySync.handover.reassign` to `server/routes/api/directorySync/directorySync.ts` and `server/routes/api/directorySync/schema.ts` with the `reassignHandover` ability
- [X] T137 [P] [US8] Create `server/emails/templates/DirectoryHandoverEmail.tsx` listing items with a **Reassign** link to the Handover tab; `beforeSend` rechecks the recipient is still an active admin
- [X] T138 [P] [US8] Implement the daily partitioned `server/queues/tasks/DirectoryHandoverSummaryTask.ts` (FR-037)
- [X] T139 [P] [US8] Implement the daily `server/queues/tasks/CleanupDirectoryHandoverTask.ts` (R12, US8-3)
- [X] T140 [US8] Create `app/scenes/Settings/DirectorySync/Handover.tsx` and `app/scenes/Settings/components/ReassignDialog.tsx` (active-member picker and the warning that holders of the existing secret keep access), add handover list and reassign to `app/stores/DirectoryConnectionsStore.ts`, and add the admin-only tab in `app/scenes/Settings/DirectorySync/index.tsx`

**Checkpoint**: quickstart.md scenario 9 passes.

---

## Phase 11: User Story 9 - A company with several workspaces (Priority: P3)

**Goal**: Each workspace connects with its own token on the same base URL; no token ever reads or changes another workspace.

**Independent Test**: With two workspaces sharing an allowed domain and separate tokens, every operation with A's token against B's ids, emails and external identifiers returns `404` or an empty list, and B's rows are unchanged after reload (quickstart.md scenario 8).

- [X] T141 [US9] Write `server/routes/scim/isolation.test.ts`: two teams listing the same allowed domain; with team A's token run `GET`, `PUT`, `PATCH`, `DELETE` on team B's user and group ids, every supported filter with B's email and `externalId`, a group member `value` from B, and `POST /Users` for an email that exists only in B (creates in A, B untouched); assert `404` / `totalResults: 0` / `400`, reload B's rows and compare; both teams share the base URL and deactivating the same person through each token suspends only that workspace's account (FR-004, SC-007)
- [X] T142 [US9] Fix any scoping gap found by T141 in `server/routes/scim/scope.ts` and the route or command that bypassed it (no change expected)

**Checkpoint**: All user stories are independently functional.

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Audit trail presentation, observability and end-to-end validation across stories.

- [X] T143 Include directory events (`actorId IS NULL AND authType = 'directory'`) in `events.list` with `auditLog: true` in `server/routes/api/events/events.ts` and return `actor: null` for them in `server/presenters/event.ts`, with tests in `server/routes/api/events/events.test.ts` (FR-054, F5)
- [X] T144 [P] Label null-actor events "Directory sync" in `app/models/Event.ts`
- [X] T145 [P] Add a test in `server/routes/scim/index.test.ts` asserting application logs and metrics tags for SCIM requests never contain the token, a password or a request body (FR-056, R22)
- [X] T146 [P] Add JSDoc to every new exported function and class under `server/routes/scim/`, `server/commands/directory*.ts`, `server/commands/handoverReassigner.ts`, `server/commands/userRoleChanger.ts` and `server/utils/DirectorySyncRedactor.ts`
- [X] T147 Run `yarn format`, `yarn lint` and `yarn tsc`, then each test file listed in quickstart.md "Automated checks", and fix failures
- [ ] T148 Walk through quickstart.md manual scenarios 1–10 against a running instance and record deviations
- [ ] T149 Run the IdP conformance steps in quickstart.md "IdP conformance" (Okta, Entra ID, JumpCloud, OneLogin) and add a fixture to `server/routes/scim/users.test.ts` or `server/routes/scim/groups.test.ts` for any request that failed (SC-003)
- [ ] T150 Run the load check in quickstart.md "Load check"; if it fails, revisit research R16 before changing `server/routes/scim/users.ts` (SC-005)

---

## Implementation notes (recorded by `/speckit-implement`)

Decisions made without a reviewer available, and deviations from the plan:

- **`events.authType` (T008)**: the column is a plain string in this codebase, not a Postgres enum. The migration adds the value only when an enum type exists and is otherwise a no-op; `down` does nothing.
- **Creator of directory-made rows**: `groups.createdById` and `group_users.createdById` are `NOT NULL`, so groups and memberships created by the directory are attributed to the admin who turned the feature on (else the longest-standing admin) via `DirectoryConnection.getAttributionUserId()`. Audit events for the same changes still have a null actor and `authType = "directory"`.
- **Sync log bodies**: `DirectorySyncLog.requestBody` / `responseBody` are typed as JSON objects (a non-object JSON body is stored under a `value` key) to keep Sequelize's types tractable.
- **Team presentation**: `TeamPreference.DirectorySync` is not included in the presented `preferences` (the client posts that object back to `teams.update`, which rejects the key). The client reads a new top-level `directorySyncEnabled` instead.
- **Directory groups while the feature is off**: they become editable and deletable by hand; deleting one also removes its directory link, so the identity provider creates a fresh group if the feature returns.
- **Admin suspending a directory-suspended person**: converts the suspension into an admin suspension (the `directorySuspendedAt` marker is cleared by the model invariant), so the directory can no longer reactivate that person.
- **Sign-in service `directory`** is exempt from the SSO revalidation that runs on `auth.info`, like email sign-in.
- **Directory managers and suspended people**: `users.list` shows suspended people to anyone with `manageDirectorySync`, so "Suspended by <IdP>" is visible to directory managers as the UI contract requires.
- **Unknown paths under `/scim/v2`** return a SCIM `404` rather than falling through to the web app.
- **`Model.insertEvent`** derives `teamId` from the group for group-membership events, which directory contexts (no actor) otherwise left empty.
- **UI**: the `/settings/directory-sync/:tab` route is registered in `app/routes/settings.tsx`; the log and handover lists use "Load more" paging; the reassign dialog offers the first 100 active non-guest members.
- **T110**: the admin-only routes exercised by the permission matrix are `teams.update`, `users.suspend`, `users.update_role` and `users.update`; `authenticationProviders.update` is not in the matrix.
- **T142**: the isolation suite found no scoping gap, so no fix was needed.

Verification that was run:

- `yarn tsc`, `yarn lint` (no errors) and `oxfmt` on every changed file.
- All eight migrations applied, rolled back and re-applied.
- Every test file in quickstart.md "Automated checks" plus the surrounding suites (`server/routes/scim`, `server/routes/api/{directorySync,users,groups,events,teams,auth}`, `server/routes/auth`, `server/policies`, `server/queues`, `server/emails`, `server/models`, `server/presenters`, `server/utils/oauth`, `plugins/webhooks`, `app/models`, `app/stores`, `app/scenes/Settings`): all passing.
- A production build (server and frontend) started against an empty database.

Open tasks, and why:

- **T148 (partly done)**: scenarios 1, 2, 3, 4, 6, 7 and 10 were walked through over HTTP (management API, `/scim/v2`, database checks) against the production build and behaved as described, with no server errors logged. Not done: anything requiring a browser (no headless browser can run in this environment, so the Settings screens were never rendered), signing in as a second person (scenario 5, the session cut-off and Get started steps of scenarios 2–3, and scenario 9, which have automated coverage only), scenario 8 (automated coverage in `server/routes/scim/isolation.test.ts`) and the `DIRECTORY_SYNC_ENABLED=false` restart of scenario 10. `events.list` with `auditLog: true` is plan-gated on that instance; the events were checked in the database instead.
- **T149 (not run)**: needs a publicly reachable instance and Okta, Entra ID, JumpCloud and OneLogin tenants. IdP request shapes are covered only by the fixtures in `server/routes/scim/users.test.ts`.
- **T150 (not run)**: the 9,000-user, 15-minute load check was not performed.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup. Migrations T008–T015 run in order; models after their migrations; BLOCKS all user stories.
- **US1 (Phase 3)**: Depends on Foundational. Provides the SCIM app, authentication, scope helpers, logging and the settings scene that every later story extends.
- **US2 (Phase 4)**: Depends on US1 (SCIM app, scope, presenters).
- **US3 (Phase 5)**: Depends on US2 (`directoryUserProvisioner`, `users.ts` write routes).
- **US4 (Phase 6)**: Depends on US2 (role evaluator, `userRoleChanger`, `patch.ts`, `schema.ts`).
- **US5 (Phase 7)**: Depends on US1; T112 depends on T069 (US2); the matrix in T110 covers routes from later stories only as they exist.
- **US6 (Phase 8)**: Depends on US1 (log rows are written there).
- **US7 (Phase 9)**: Depends on US2 and US3 (create, reactivation, secret rotation).
- **US8 (Phase 10)**: Depends on US3 (`directorySuspendedAt`, kept OAuth grants).
- **US9 (Phase 11)**: Depends on US2, US3 and US4 (endpoints under test).
- **Polish (Phase 12)**: Depends on all desired stories.

### User Story Dependencies

```text
Setup → Foundational → US1 ─┬─▶ US2 ─┬─▶ US3 ─┬─▶ US7
                            │        │        └─▶ US8
                            │        └─▶ US4 ───▶ US9 (also needs US3)
                            ├─▶ US5 (T112 needs US2)
                            └─▶ US6
```

US4, US5 and US6 can proceed in parallel once US2 is done; US7 and US8 in parallel once US3 is done.

### Within Each User Story

- Tests are written first and must fail before implementation.
- Schemas and parsers before commands; commands before routes; server before client.
- Several stories edit the same files in sequence — `server/routes/api/directorySync/directorySync.ts` and its `schema.ts` and test (US1, US4, US6, US8), `server/routes/scim/users.ts` (US1, US2, US3), `server/commands/directoryUserProvisioner.ts` (US2, US3, US7), `server/policies/user.ts` and `server/routes/api/users/users.ts` (US2, US3, US4, US5), `app/scenes/Settings/DirectorySync/index.tsx` (US1, US4, US6, US8). Do not run stories that share a file in parallel on the same branch without coordinating those edits.

### Parallel Opportunities

- All of Phase 1.
- T016–T020 (models), then T025 and T029.
- Within each story, all test tasks marked [P] together; then the [P] implementation tasks listed for that story.

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Tests in server/commands/directoryTokenRotator.test.ts"
Task: "Tests in server/routes/api/directorySync/directorySync.test.ts"
Task: "Tests in server/routes/scim/middlewares/scimAuthentication.test.ts"
Task: "Tests in server/routes/scim/middlewares/scimRateLimiter.test.ts"
Task: "Tests in server/utils/DirectorySyncRedactor.test.ts"
Task: "Tests in server/routes/scim/middlewares/scimLogger.test.ts"
Task: "Tests in server/routes/scim/filter.test.ts"
Task: "Tests in server/routes/scim/discovery.test.ts and server/routes/scim/users.test.ts"

# Launch independent building blocks together:
Task: "SCIM error helpers in server/routes/scim/errors.ts"
Task: "scimRateLimiter in server/routes/scim/middlewares/scimRateLimiter.ts"
Task: "DirectorySyncRedactor in server/utils/DirectorySyncRedactor.ts"
Task: "Filter parser in server/routes/scim/filter.ts"
Task: "Discovery documents in server/routes/scim/discovery.ts"
Task: "Connection presenter in server/presenters/directoryConnection.ts"
```

## Parallel Example: User Story 2

```bash
Task: "User request schemas in server/routes/scim/schema.ts"
Task: "PATCH interpreter in server/routes/scim/patch.ts"
Task: "Extract server/commands/userRoleChanger.ts"
Task: "SSO overwrite guard in server/commands/userProvisioner.ts"
Task: "User presenter fields in server/presenters/user.ts"
Task: "Client fields in app/models/User.ts"
Task: "ManagedBadge in app/scenes/Settings/components/ManagedBadge.tsx"
```

## Parallel Example: User Story 4

```bash
Task: "Group schemas in server/routes/scim/schema.ts"
Task: "Group PATCH paths in server/routes/scim/patch.ts"
Task: "Group resource in server/routes/scim/presenters.ts"
Task: "DirectoryRoleReevaluationTask in server/queues/tasks/DirectoryRoleReevaluationTask.ts"
Task: "Mapping presenter in server/presenters/directoryRoleMapping.ts"
Task: "Client model and store for role mappings"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: quickstart.md scenarios 1 and 7
5. Demo: an IdP's connection test passes against a workspace token

US1 alone connects a directory but provisions nobody. The smallest release that delivers the feature's promise is US1 + US2 + US3 (all P1).

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → connection test passes (MVP demo)
3. US2 → joiners provisioned and linked
4. US3 → leavers suspended everywhere → **first shippable increment (all P1)**
5. US4, US5, US6 → roles and groups, delegation, sync log
6. US7, US8 → welcome email, handover
7. US9 → isolation suite; then Polish (audit presentation, conformance, load)

### Parallel Team Strategy

1. Team completes Setup + Foundational + US1 together.
2. Developer A: US2 → US3 → US7. Developer B (after US2): US4 → US9. Developer C: US6, then US5, then US8 after US3.
3. Coordinate edits to the shared files listed under "Within Each User Story".

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- Field constraints live in data-model.md; tasks cite `Entity.field` instead of repeating them
- Server tests that use `vi.mock` or `vi.resetModules` must start with `// @vitest-isolate true`
- Do not add translation strings by hand and do not create Markdown files outside `specs/`
- Items marked **Review** in research.md (R11, R18, R13, R15, R16) and spec.md's "Decisions that depart from the PRD" are implemented as decided; they remain open for the engineering lead
- Commit after each task or logical group; stop at any checkpoint to validate the story independently
