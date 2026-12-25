# Tasks: Directory Sync (SCIM 2.0 Provisioning)

**Input**: Design documents from `/specs/001-directory-sync-scim/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (`scim-v2.openapi.yaml`, `directory-sync-settings.openapi.yaml`), quickstart.md

**Tests**: Included. `plan.md` (Testing) and `quickstart.md` (section 12) require Vitest tests colocated with each server command, model, policy and route, plus a SCIM conformance suite and frontend component tests. `AGENTS.md` requires unit tests for business logic. Server tests that use `vi.mock` or `vi.resetModules` start with `// @vitest-isolate true`.

**Organization**: Tasks are grouped by user story (spec.md priorities P1, P2, P3) so each story can be implemented and tested independently after the Foundational phase.

**Citation rule**: Constrained fields are cited as `data-model.md` `Entity.field`. Each constrained field is cited in at least one implementing task below.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story the task belongs to (US1 to US7). Setup, Foundational and Polish tasks have no story label.
- Every description includes the exact file path.

## Path Conventions

Monorepo layout from `plan.md` Structure Decision:

- Core domain: `server/models/`, `server/migrations/`, `server/commands/`, `server/policies/`, `server/presenters/`, `server/queues/`, `server/routes/scim/`, `server/emails/templates/`
- Plugin: `plugins/directory-sync/server/` and `plugins/directory-sync/client/`
- Shared types: `shared/types/`
- Frontend integration: `app/scenes/Settings/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature switch, shared types, error class and plugin skeleton

- [X] T001 [P] Add a boolean `DIRECTORY_SYNC_ENABLED` setting (default `true`, validated) to `server/env.ts`, following `plan.md` Constraints and `research.md` D12
- [X] T002 [P] Create `shared/types/directorySync.ts` with the `DirectoryRole` enum (`admin`, `member`, `viewer`, `guest`) and the `DirectoryConnectionState` enum, for use by client and server
- [X] T003 [P] Create `plugins/directory-sync/plugin.json` with id `directory-sync`, a priority and a description, following `plugins/passkeys/plugin.json`
- [X] T004 [P] Create the plugin server entry `plugins/directory-sync/server/index.ts` with an empty `PluginManager.add` registration, gated by `env.DIRECTORY_SYNC_ENABLED`
- [X] T005 [P] Create the plugin client entry `plugins/directory-sync/client/index.tsx` with an empty registration, gated by `env.DIRECTORY_SYNC_ENABLED`
- [X] T006 [P] Add a `DirectoryConflictError` class (HTTP 409, user-friendly message, no sensitive data) to `server/errors.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, shared token, role, logging, authorization and SCIM router skeleton. Every user story depends on this phase.

**CRITICAL**: No user story work can begin until this phase is complete.

### Schema and models

- [X] T007 Generate with `yarn sequelize migration:create --name=add-directory-sync` and implement `server/migrations/<timestamp>-add-directory-sync.js` (non-concurrent parts, inside a transaction). Create tables `directory_connections`, `directory_role_mappings` and `directory_sync_logs`, and add columns `users.directoryConnectionId`, `users.scimExternalId`, `users.directorySuspendedAt` and `groups.directoryManaged`. Add the unique `teamId` on connections, unique `(connectionId, groupExternalId)` on mappings, partial unique `(teamId, scimExternalId)` where not null, partial index on `users.directoryConnectionId` where not null, `(teamId, createdAt)` and GIN on `identifiers` for logs. Field definitions per `data-model.md` `DirectoryConnection.*`, `DirectoryRoleMapping.*`, `DirectorySyncLog.*`, `User.directoryConnectionId`, `User.scimExternalId`, `User.directorySuspendedAt` and `Group.directoryManaged`
- [X] T008 Generate with `yarn sequelize migration:create --name=add-directory-users-lower-email-index` and implement `server/migrations/<timestamp>-add-directory-users-lower-email-index.js` as a non-transactional migration that runs `CREATE INDEX CONCURRENTLY` on `(teamId, lower(email))` for `users`, per `data-model.md` `User` constraints and `AGENTS.md` migration rules. Follow the existing concurrent index migration pattern in `server/migrations/`
- [X] T009 [P] Create the Sequelize model `server/models/DirectoryConnection.ts` with fields per `data-model.md` `DirectoryConnection.providerType`, `enabled`, `currentTokenHash` (string(64)), `previousTokenHash` (string(64)), `previousTokenExpiresAt`, `tokenCreatedAt`, `defaultRole` (enum), `createdById`, `lastRequestAt`. Enforce the validation rules: a token hash is required when `enabled` is true, `defaultRole` is one of the four roles, and `previousTokenExpiresAt` is set only when `previousTokenHash` is set
- [X] T010 [P] Create the Sequelize model `server/models/DirectoryRoleMapping.ts` with `data-model.md` `DirectoryRoleMapping.groupExternalId` (string(255)) and `DirectoryRoleMapping.role` (enum), `connectionId` with `ON DELETE CASCADE`, and the unique `(connectionId, groupExternalId)` constraint
- [X] T011 [P] Create the Sequelize model `server/models/DirectorySyncLog.ts` with all fields in `data-model.md` `DirectorySyncLog`: `method` (string(10)), `path` (string(512)), `resource` (string(32)), `status` (integer), `durationMs` (integer), `tokenPresented` (boolean), `requestHeaders`, `requestBody`, `responseBody`, `identifiers` (text[]), `truncatedName` (text), `connectionId`, `teamId` and `createdAt`
- [X] T012 [P] Add the `directoryConnectionId`, `scimExternalId` and `directorySuspendedAt` attributes to `server/models/User.ts` per `data-model.md` `User.directoryConnectionId`, `User.scimExternalId` (string(255)) and `User.directorySuspendedAt`. Add the `DirectoryManager` value to the `UserFlag` enum (find its declaration first, per `research.md` D13)
- [X] T013 [P] Add the `directoryManaged` boolean attribute, default `false` and not null, to `server/models/Group.ts` per `data-model.md` `Group.directoryManaged`
- [X] T014 Register `DirectoryConnection`, `DirectoryRoleMapping` and `DirectorySyncLog` in `server/models/index.ts` (depends on T009 to T011)
- [X] T015 [P] Add directory connection and directory-managed person factories to `server/test/factories.ts` (per `plan.md` Structure: test/factories.ts)

### Shared token, role and logging primitives

- [X] T016 Create `server/commands/directoryTokenRotation.ts` with generate (32 random bytes, base64url, shown once), rotate (move the current hash to `previousTokenHash` and set `previousTokenExpiresAt = now + 1 hour`) and verify (SHA-256 via `hash` and `safeEqual` from `server/utils/crypto.ts`, accepting the current hash, or the previous hash while `previousTokenExpiresAt` has not passed). Hash fields per `data-model.md` `DirectoryConnection.currentTokenHash`, `DirectoryConnection.previousTokenHash`, `DirectoryConnection.previousTokenExpiresAt` and `DirectoryConnection.tokenCreatedAt`. Plus `server/commands/directoryTokenRotation.test.ts`
- [X] T017 Create `server/commands/directoryRoleCalculator.ts` with the order explicit role (valid values only, per FR-011) then highest mapped group role (admin > member > viewer > guest, using the `UserRoleHelper` ordering) then the connection's default role. Role values per `data-model.md` `DirectoryRoleMapping.role` and `DirectoryConnection.defaultRole`. Plus `server/commands/directoryRoleCalculator.test.ts`
- [X] T018 Create `server/commands/directoryLogRecorder.ts` with: redaction of the `authorization` header to `"[redacted token presented]"`, setting `tokenPresented`, stripping any token parameter from `path`, extracting lowercased email and external identifiers from the body and path at any depth into `identifiers`, storing the full original group name in `truncatedName` when it is cut to 255 characters, and writing the row after the response has been sent. Field constraints per `data-model.md` `DirectorySyncLog.method`, `DirectorySyncLog.path`, `DirectorySyncLog.resource`, `DirectorySyncLog.status`, `DirectorySyncLog.tokenPresented`, `DirectorySyncLog.identifiers` and `DirectorySyncLog.truncatedName`. Plus `server/commands/directoryLogRecorder.test.ts` covering nested credentials and a search for the token value across the table
- [X] T019 Create `server/policies/directoryConnection.ts` with `read` and `manage` allowed for admins or users with `UserFlag.DirectoryManager`, and `delete` allowed for admins only (cancan-style, per `research.md` D13). Plus `server/policies/directoryConnection.test.ts`

### SCIM protocol plumbing

- [X] T020 Create `server/routes/scim/schema.ts` with Zod request schemas that use the `server/middlewares/validate` middleware. Accept and ignore unknown attributes (FR-005), enforce an explicit body size limit, and define the SCIM error body shape (RFC 7644)
- [X] T021 Create `server/routes/scim/middleware.ts` with: bearer token authentication through `directoryTokenRotation` (401 SCIM error for missing, unknown or expired tokens), a rate limit of 50 requests per second per token hash on `Redis.ephemeralClient` with an in-memory insurance limiter (429 with `Retry-After` and a SCIM error body, FR-033), `lastRequestAt` update on each authenticated request (`data-model.md` `DirectoryConnection.lastRequestAt`), and sync log capture for every response, including refusals, through `directoryLogRecorder`
- [X] T022 Create `server/routes/scim/index.ts` as the router for `/scim/v2` with the middleware from T021 and mount it in `server/routes/index.ts` before the catch-all app router, next to the `oauth` and `mcp` routers. Do not mount it when `env.DIRECTORY_SYNC_ENABLED` is false, so it returns 404
- [X] T023 Create `server/routes/scim/scim.test.ts` with the shared fixtures, and cover the feature switch (404 when disabled), missing or unknown token (401, logged), and the rate limit (429 with `Retry-After` above 50 requests per second). Mark this file with `// @vitest-isolate true` if it uses `vi.mock`

**Checkpoint**: Foundation ready. The SCIM router authenticates, rate-limits and logs requests. User story implementation can now begin.

---

## Phase 3: User Story 1 - Connect a company directory to the workspace (Priority: P1) 🎯 MVP

**Goal**: A workspace admin enables Directory Sync. An admin or directory manager generates a token, copies the SCIM base URL and token, and runs the identity provider's connection test. The test request appears in the sync log within a second.

**Independent Test**: Enable Directory Sync as an admin, generate a token, call `ServiceProviderConfig` with it, and confirm the request appears in the sync log with its status. Then send an unknown token and confirm a 401 entry is logged.

**Maps to**: spec US1 acceptance scenarios 1 to 4; FR-003, FR-029, FR-030, FR-031, FR-032, FR-034; contracts `directory-sync-settings.openapi.yaml` (`directorySync.info`, `enable`, `disable`, `tokens.create`, `tokens.rotate`) and `scim-v2.openapi.yaml` (`ServiceProviderConfig`, `ResourceTypes`, `Schemas`).

### Tests for User Story 1

- [X] T024 [P] [US1] Add `server/commands/directoryConnectionToggle.test.ts` covering enable (admin only, no token yet), disable (sets `enabled` false and clears `currentTokenHash`, `previousTokenHash` and `previousTokenExpiresAt`, FR-032) and non-admin refusal

### Implementation for User Story 1

- [X] T025 [P] [US1] Create `server/commands/directoryConnectionToggle.ts` with enable and disable commands in a transaction. Set `createdById` on enable per `data-model.md` `DirectoryConnection.createdById`, and keep the `enabled` default of `true` per `DirectoryConnection.enabled`. Disable keeps all accounts' state unchanged (FR-032)
- [X] T026 [P] [US1] Create `server/presenters/directoryConnection.ts` that returns the state, provider label, default role, the SCIM base URL built from the configured app URL and `/scim/v2`, and the timestamps. It must never return a hash, and the token value is returned only by the create and rotate responses
- [X] T027 [US1] Add `directorySyncAvailable` (default `true`) to the team presenter in `server/presenters/team.ts`, as the cloud integration point in `research.md` D12
- [X] T028 [US1] Create `plugins/directory-sync/server/api/schema.ts` with Zod schemas for the `directorySync.info`, `enable`, `disable`, `tokens.create` and `tokens.rotate` request bodies, per `directory-sync-settings.openapi.yaml`
- [X] T029 [US1] Create `plugins/directory-sync/server/api/directoryConnection.ts` with the RPC handlers `directorySync.info`, `directorySync.enable`, `directorySync.disable` (admin only, FR-029), `directorySync.tokens.create` and `directorySync.tokens.rotate` (admin or directory manager, FR-030). Keep the handlers thin and use the policy from T019. Register them in `plugins/directory-sync/server/index.ts` with `Hook.API`
- [X] T030 [P] [US1] Create `server/routes/scim/discovery.ts` with `ServiceProviderConfig`, `ResourceTypes` and `Schemas` responses per `contracts/scim-v2.openapi.yaml`, and mount them in `server/routes/scim/index.ts`
- [X] T031 [US1] Add `server/routes/scim/discovery.test.ts` (or extend `server/routes/scim/scim.test.ts`) to cover the discovery documents returning 200 with a valid token and a sync log entry being written for the request
- [X] T032 [US1] Add token acceptance cases to `server/routes/scim/scim.test.ts`: the previous token is accepted within one hour of rotation and refused after `previousTokenExpiresAt` (FR-031, `data-model.md` `DirectoryConnection.previousTokenExpiresAt`), and the token is never present in the logged row
- [X] T033 [P] [US1] Create `plugins/directory-sync/client/stores/DirectorySyncStore.ts` as a MobX store using `CoalescedFetch` for fetches, with actions for loading the connection, enabling, disabling and creating or rotating the token
- [X] T034 [P] [US1] Create `plugins/directory-sync/client/components/TokenDisplay.tsx` that shows the token once, with copy actions for the token and the SCIM base URL, accessible labels and no persistent display after reload
- [X] T035 [US1] Create `plugins/directory-sync/client/scenes/DirectorySync.tsx` with the connection section (enable toggle, token generation or rotation, base URL), and register the Settings route and navigation entry in `plugins/directory-sync/client/index.tsx`, shown only when the feature is enabled
- [X] T036 [P] [US1] Add `plugins/directory-sync/client/components/TokenDisplay.test.tsx` covering the one-time display and the copy actions

**Checkpoint**: User Story 1 complete. Connection test passes with a token and logs appear. Story is independently testable.

---

## Phase 4: User Story 2 - A new joiner is ready on day one (Priority: P1)

**Goal**: IT assigns a new hire to the Outline application. Before their first day, Outline has an account with the correct role, linked case-insensitively by email, and a welcome email with a **Get started** button that signs them in directly.

**Independent Test**: Create a person through `POST /scim/v2/Users`, confirm the account exists with the expected role, and that the welcome email is sent. Then open the welcome link and confirm a signed-in session. Repeat with the email in a different case and confirm no second account is created.

**Maps to**: spec US2 acceptance scenarios 1 to 7; FR-001, FR-002, FR-005, FR-006, FR-007, FR-008, FR-015, FR-016, FR-017; `research.md` D6, D14, D15; Entra ID username lookup before creation; OneLogin untyped email list.

### Tests for User Story 2

- [X] T037 [P] [US2] Add `server/commands/directoryProvisionUser.test.ts` covering creation, case-insensitive linking to an existing account (FR-006), the conflict with two accounts in different letter cases (no change), and the email rule that `userName` equals the primary work email (FR-007)
- [X] T038 [P] [US2] Add `server/commands/directoryWelcomeLink.test.ts` covering the 7-day expiry, reuse on several devices within the window, and refusal once the account is suspended
- [X] T039 [P] [US2] Add `server/emails/templates/DirectoryWelcomeEmail.test.tsx` that calls the template's send path directly and asserts the mailer is not called when the recipient is suspended or missing (`AGENTS.md` subscription check rule)

### Implementation for User Story 2

- [X] T040 [US2] Create `server/commands/directoryProvisionUser.ts` with create-or-link: look up `lower(email) = lower(:email)` within `teamId`, return `DirectoryConflictError` when two accounts match, otherwise create or update the account in a `sequelize.transaction`. Set `scimExternalId` and `directoryConnectionId` per `data-model.md` `User.scimExternalId` and `User.directoryConnectionId`, set name and title, and set the role through `directoryRoleCalculator`. Email field per `data-model.md` `User` (account email equals the primary work email, FR-007)
- [X] T041 [US2] Schedule the welcome email and the `UploadUserAvatarTask` avatar import from `server/commands/directoryProvisionUser.ts` through `afterCommit`, with non-fatal scheduling so a queue failure does not fail the committed write (`AGENTS.md`). Photo import follows `server/queues/tasks/UploadUserAvatarTask.ts`
- [X] T042 [US2] Create `server/commands/directoryWelcomeLink.ts` that issues a JWT with `type: "directory-welcome"`, `expiresAt = sentAt + 7 days`, signed with `user.jwtSecret`, and builds `{teamUrl}/auth/directory-welcome?token=...` (`research.md` D6)
- [X] T043 [US2] Extend the `allowedTypes` list in the JWT verification in `server/utils/jwt.ts` (through `getUserForJWT`) with `"directory-welcome"`, so suspended users are rejected by the existing check
- [X] T044 [US2] Add the `GET /auth/directory-welcome` route in the auth router under `server/routes/auth/`. Sign in through the same session helper as the existing email sign-in route, and redirect to the home page. Do not log this route's query string (`research.md` D6)
- [X] T045 [P] [US2] Create `server/emails/templates/DirectoryWelcomeEmail.tsx` with the standard welcome wording used by `server/emails/templates/WelcomeEmail.tsx`, a **Get started** button linking to the welcome route, and a `beforeSend` that reloads the recipient and returns false when the account is suspended or missing (FR-015)
- [X] T046 [P] [US2] Create `server/presenters/scimUser.ts` that formats a person as a SCIM `User` resource (id, userName, name, emails, active, `urn:ietf:params:scim:schemas:extension:outline` role attribute)
- [X] T047 [US2] Extend `server/routes/scim/schema.ts` with the `Users` create normalization: ignore the `password` attribute (Okta), treat the first entry as primary when the email type is missing (OneLogin), and enforce the 255-character limit on `userName` and external identifiers per `data-model.md` `User.scimExternalId`
- [X] T048 [US2] Create `server/routes/scim/users.ts` with `GET /Users/:id`, `GET /Users` (filters: username equals, external identifier equals, work email equals, identifier equals, with an invalid-filter error for any other filter, FR-002, plus `startIndex` and `count`) and `POST /Users`. Look up by username before creation (Entra ID) and return 201 for creation or 200 for linking. Mount the router in `server/routes/scim/index.ts`
- [X] T049 [US2] Add the joiner cases to `server/routes/scim/scim.test.ts`: create returns 201 with a UUID id and `active` true, a mixed-case email links to the existing account without a second account, the `password` attribute is ignored, and an invalid filter returns the SCIM invalid-filter error

**Checkpoint**: User Story 2 complete. Joiners get accounts, linking and welcome links. Story is independently testable.

---

## Phase 5: User Story 3 - Leavers lose access in one step (Priority: P1)

**Goal**: When IT deactivates or unassigns a person, the account is suspended in every company workspace, open web and collaboration sessions end, new sign-ins are refused, and API keys and OAuth authorizations keep working for 14 days with a daily admin handover email.

**Independent Test**: Deactivate a provisioned person through a SCIM `PATCH`, then confirm within 60 seconds that an open browser session is signed out and a new sign-in is refused. Create an API key before deactivation and confirm it works within the 14-day window and fails after it (set `directorySuspendedAt` back in a test database).

**Maps to**: spec US3 acceptance scenarios 1 to 6; FR-004, FR-010, FR-019, FR-020, FR-021; `research.md` D7, D8, D10; SC-001; quirks for Okta string booleans, Entra ID path-less PATCH and JumpCloud PUT.

### Tests for User Story 3

- [X] T050 [P] [US3] Add `server/commands/directorySuspendUser.test.ts` (with `// @vitest-isolate true` because it mocks the collaboration invalidation) covering suspension in every company workspace (D10), idempotent suspension of an already suspended person, reactivation clearing `directorySuspendedAt`, and invalidation called only after commit
- [X] T051 [P] [US3] Add a test in `server/middlewares/authentication.test.ts` covering that API keys and OAuth access tokens of a person with `directorySuspendedAt` set are accepted while `now < directorySuspendedAt + 14 days`, refused afterwards, and that manual suspensions (no `directorySuspendedAt`) keep their existing behavior (D7)
- [X] T052 [P] [US3] Add `server/queues/tasks/DirectoryHandoverNotificationsTask.test.ts` covering that the admin email is sent only when at least one key or authorization is in its window, and that it lists each one with a Reassign action

### Implementation for User Story 3

- [X] T053 [US3] Create `server/commands/directorySuspendUser.ts` with suspend and reactivate commands. Suspend sets `suspendedAt`, `directorySuspendedAt` and a null `suspendedById` per `data-model.md` `User.directorySuspendedAt` and the existing `User.suspendedById` field, in one transaction for every company workspace whose matching account has the same email (case-insensitive). Reactivate clears both and schedules the welcome email through `afterCommit` (FR-015). Suspension of an already suspended person succeeds with no change (edge case)
- [X] T054 [US3] Call `AuthenticationExtension.invalidate` for the person's scopes from `server/commands/directorySuspendUser.ts` after commit (`research.md` D8). Add a per-user scope to `server/collaboration/AuthenticationExtension.ts` if the existing `invalidate(scope)` does not already accept one (verification item in D8)
- [X] T055 [US3] Update the suspended-user error message path (the `UserSuspendedError` used by the suspension check) so directory suspensions show "Suspended by <IdP>" using the connection's `providerType` rather than an admin email (`data-model.md` `User.suspendedById` note)
- [X] T056 [US3] Add the handover exception to `server/middlewares/authentication.ts`: API key and OAuth authorization checks pass while `now < directorySuspendedAt + 14 days`. Session JWT checks stay unchanged (FR-020, `research.md` D7). Verify first whether OAuth access tokens are checked in the same branch, and apply the same exception there if they are checked elsewhere
- [X] T057 [US3] Extend `server/routes/scim/schema.ts` with normalization for `active` sent as a string `"true"` or `"false"` (Okta), and for a path-less PATCH whose `value` is an object, applied as if each key had a path (Entra ID)
- [X] T058 [US3] Extend `server/routes/scim/users.ts` with `PATCH /Users/:id` (suspend or reactivate through `directorySuspendUser`), `PUT /Users/:id` handling for `active` changes (JumpCloud sends PUT for every change) and `DELETE /Users/:id`, which suspends the account and never deletes it (FR-004)
- [X] T059 [P] [US3] Create `server/queues/tasks/DirectoryHandoverNotificationsTask.ts` as a daily `CronTask` for keys and OAuth authorizations of people whose `directorySuspendedAt` is within 14 days, and register it in `server/routes/api/cron/cron.ts`
- [X] T060 [P] [US3] Create `server/emails/templates/DirectoryHandoverEmail.tsx` with one row per key or authorization in its window and a **Reassign** action, sent to workspace admins only when there is at least one entry, with a `beforeSend` check that reloads each recipient (FR-020)
- [X] T061 [US3] Add the deactivation and reactivation cases to `server/routes/scim/scim.test.ts`: `PATCH` with `"active":"false"` suspends and refuses a new sign-in, `"active":"true"` reactivates, a path-less PATCH with object values is applied, `PUT` with `active` changes state, and `DELETE` suspends without removing the account or its documents

**Checkpoint**: User Story 3 complete. Leavers are suspended across workspaces, sessions end, and the handover window works. Story is independently testable.

---

## Phase 6: User Story 4 - Roles and admin rights come from the identity provider (Priority: P2)

**Goal**: Roles come from an explicit role attribute, then the highest mapped group role, then the default role. Mapping and default changes re-evaluate every directory-managed person within one minute. Pushed groups become read-only Outline groups.

**Independent Test**: Map the group `Outline-Admins` to `admin`, add a person to it through a SCIM group push, and confirm they become an admin within one minute. Confirm the Settings → Members role control is read-only and shows "Managed by <IdP>". Confirm a directory group cannot be renamed in Outline.

**Maps to**: spec US4 acceptance scenarios 1 to 8; FR-011, FR-012, FR-013, FR-014, FR-023; SC-006; `research.md` D9, D11; JumpCloud PUT for group membership; open question 3 (group names over 255 characters).

### Tests for User Story 4

- [X] T062 [P] [US4] Add `server/commands/directoryProvisionGroup.test.ts` covering the membership replace of 1,000 members applied atomically (all or no change), truncation of a name longer than 255 characters to 255 with the full name in `truncatedName`, and no role change outside the connected workspace (FR-023)
- [X] T063 [P] [US4] Add `server/queues/tasks/DirectoryRoleReevaluationTask.test.ts` covering batches of 500 with a cursor on `id`, recalculation for directory-managed people only, and no change for a non-directory-managed admin (spec US4 scenario 6)
- [X] T064 [P] [US4] Add `server/policies/group.test.ts` cases refusing rename and membership edits for `directoryManaged` groups with the reason available to the client

### Implementation for User Story 4

- [X] T065 [US4] Create `server/commands/directoryRoleMappingUpdate.ts` that replaces the mapping rows and updates the default role in one transaction. Fields per `data-model.md` `DirectoryRoleMapping.groupExternalId`, `DirectoryRoleMapping.role` and `DirectoryConnection.defaultRole`. It emits a change event for the processor in T066
- [X] T066 [P] [US4] Create `server/queues/processors/DirectoryRoleChangeProcessor.ts` that listens to mapping and default-role change events and enqueues `DirectoryRoleReevaluationTask`
- [X] T067 [P] [US4] Create `server/queues/tasks/DirectoryRoleReevaluationTask.ts` that processes directory-managed people in batches of 500 with a cursor on `id`, and applies `directoryRoleCalculator` to each (FR-012, SC-006, `research.md` D9)
- [X] T068 [US4] Add `directorySync.defaults.update` and `directorySync.roleMappings.update` RPC handlers to `plugins/directory-sync/server/api/directoryConnection.ts` with request schemas in `plugins/directory-sync/server/api/schema.ts`, calling the command from T065. Validate roles against the four allowed values
- [X] T069 [US4] Create `server/commands/directoryProvisionGroup.ts` with create and replace of membership in one transaction for up to 1,000 members (`GroupUser` bulk create and destroy with `where`, `research.md` D11). Set `externalId` and `directoryManaged = true` on the `Group` row, and truncate `name` to 255 characters per `data-model.md` `Group.name`. Store the full name in the log entry's `truncatedName` (`data-model.md` `DirectorySyncLog.truncatedName`)
- [X] T070 [US4] Create `server/routes/scim/groups.ts` with `GET /Groups/:id`, `GET /Groups` (filters: group display name equals, identifier equals), `POST /Groups`, `PUT /Groups/:id` (JumpCloud replace), `PATCH /Groups/:id` and `DELETE /Groups/:id` (deletes only directory-managed groups, and keeps all accounts and documents). Mount in `server/routes/scim/index.ts`
- [X] T071 [US4] Extend `server/routes/scim/schema.ts` with the group request schemas and member lists of up to 1,000 entries
- [X] T072 [P] [US4] Update `server/policies/group.ts` to refuse rename and membership edits for `directoryManaged` groups (FR-014), and expose `directoryManaged` in `server/presenters/group.ts` so the client can show the reason (`data-model.md` `Group.directoryManaged`)
- [X] T073 [US4] Refuse role changes for directory-managed people in the user role update path (`server/routes/api/users/users.ts` or the command it calls), with an error that names the identity provider (FR-013). Add a test for the refusal
- [X] T074 [P] [US4] Create `plugins/directory-sync/client/components/RoleMappingEditor.tsx` with the default role select and group-to-role rows, accessible labels and keyboard support
- [X] T075 [US4] Add the Roles section to `plugins/directory-sync/client/scenes/DirectorySync.tsx`, wired to `DirectorySyncStore` actions for `defaults.update` and `roleMappings.update`
- [X] T076 [P] [US4] Create `plugins/directory-sync/client/components/ManagedRoleLabel.tsx` that shows a read-only role with "Managed by <IdP>" for directory-managed people, and register it as a Members control through a plugin hook in `plugins/directory-sync/client/index.tsx`
- [X] T077 [US4] Wire the plugin hook into `app/scenes/Settings/Members.tsx` so the role control is replaced by the read-only label for directory-managed people (depends on T076)
- [X] T078 [US4] Add the group and role cases to `server/routes/scim/scim.test.ts`: group push sets the display name and membership immediately, a JumpCloud PUT on a group replaces membership, an explicit role attribute wins over group mapping, and the default role applies when nothing matches

**Checkpoint**: User Story 4 complete. Roles and groups come from the provider, and mapping changes apply within a minute. Story is independently testable.

---

## Phase 7: User Story 5 - IT helpdesk runs the connection without being an admin (Priority: P2)

**Goal**: An admin grants the "Manage directory sync" permission to a member. That member can open Directory sync, rotate tokens, edit roles and read the log, but cannot open any other settings page. Admins can remove the permission at any time.

**Independent Test**: Grant the permission to a non-admin member, sign in as that member, confirm they can open Directory sync and rotate the token, and confirm billing and security settings are refused. Remove the permission and confirm the page is refused on the next load.

**Maps to**: spec US5 acceptance scenarios 1 to 4; FR-029, FR-030; SC-010; `research.md` D13.

### Tests for User Story 5

- [X] T079 [P] [US5] Add `plugins/directory-sync/server/api/directoryConnection.test.ts` covering `directorySync.managers.update` as admin-only, and that a manager's `tokens.rotate` succeeds while the admin-only RPCs are refused
- [X] T080 [P] [US5] Add `plugins/directory-sync/server/api/access.test.ts` that checks each protected settings policy refuses a directory manager, and that removing the flag takes effect on the next request (SC-010)

### Implementation for User Story 5

- [X] T081 [US5] Add `directorySync.managers.update` to `plugins/directory-sync/server/api/directoryConnection.ts` (admin only, FR-029). Set or clear `UserFlag.DirectoryManager` by replacing the `flags` object, never by mutating it in place (`AGENTS.md`), and reload the user in the test
- [X] T082 [US5] Audit the existing settings routes under `server/routes/api/` to confirm each one checks the admin role on the server (`research.md` D13 verification item), and fix any route that a directory manager could reach
- [X] T083 [US5] Update the client route guard in `app/scenes/Settings/` so a directory manager can open only the Directory sync page, and every other settings page is refused (FR-030)
- [X] T084 [P] [US5] Create `plugins/directory-sync/client/components/ManagerToggle.tsx` with the "Allow managing directory sync" action for admins on the Members control, and register it through the plugin hook in `plugins/directory-sync/client/index.tsx`

**Checkpoint**: User Story 5 complete. Helpdesk can run the connection without admin rights. Story is independently testable.

---

## Phase 8: User Story 6 - Troubleshoot a failed sync from the log (Priority: P2)

**Goal**: Admins and directory managers see every provisioning request with its time, method, path, status, duration, headers, request and response bodies. They filter by status range, method, resource, and by email or external identifier anywhere in the request, and download the filtered entries as JSON. Entries are removed after 30 days.

**Independent Test**: Send a request that fails validation, find it by the email in its body and by status `4xx`, confirm the request body matches what was sent, and download the filtered result. Confirm the token value is not in the download.

**Maps to**: spec US6 acceptance scenarios 1 to 6; FR-024, FR-025, FR-026, FR-027, FR-028; SC-005; `research.md` D5.

### Tests for User Story 6

- [X] T085 [P] [US6] Add `plugins/directory-sync/server/api/directoryLogs.test.ts` covering status range, method, resource and identifier filters (including an email found only in a nested body), the time-range bound on the free-text search, and that the download contains exactly the filtered entries in the list shape
- [X] T086 [P] [US6] Add `server/queues/tasks/CleanupOldDirectorySyncLogsTask.test.ts` covering deletion of entries older than 30 days in batches of 1,000 and retention of newer entries (FR-027)

### Implementation for User Story 6

- [X] T087 [US6] Add the log filter schema to `plugins/directory-sync/server/api/schema.ts` (status range, method, resource, identifier, free text, time range), rejecting invalid values with a validation error
- [X] T088 [US6] Create `plugins/directory-sync/server/api/directoryLogs.ts` with the `directorySync.logs.list` handler (paginated, identifier search with `@>` or `&&` on `identifiers`, free text with `requestBody::text ILIKE` within a time range, and the `(teamId, createdAt)` index per `data-model.md` `DirectorySyncLog`). Register it in `plugins/directory-sync/server/index.ts`
- [X] T089 [US6] Add the `directorySync.logs.download` handler to `plugins/directory-sync/server/api/directoryLogs.ts`, serializing the filtered entries server-side in the same shape the list returns (FR-026)
- [X] T090 [P] [US6] Create `server/presenters/directorySyncLog.ts` with the log entry shape (time, method, path, status, duration, headers, request and response bodies, `truncatedName`, `tokenPresented`). It must never include a token value
- [X] T091 [P] [US6] Create `server/queues/tasks/CleanupOldDirectorySyncLogsTask.ts` as a daily `CronTask` that deletes rows where `createdAt < now - 30 days` in batches of 1,000 (`data-model.md` Retention), and register it in `server/routes/api/cron/cron.ts`
- [X] T092 [P] [US6] Create `plugins/directory-sync/client/components/SyncLogTable.tsx` with the filters, paginated table, detail drawer showing request and response as received, and a **Download** action that downloads the filtered result, with accessible labels
- [X] T093 [US6] Add log loading (paginated, with `CoalescedFetch` or `KeyedCoalescedFetch`) and download actions to `plugins/directory-sync/client/stores/DirectorySyncStore.ts`
- [X] T094 [US6] Add the Log section to `plugins/directory-sync/client/scenes/DirectorySync.tsx`, rendering `SyncLogTable`

**Checkpoint**: User Story 6 complete. Log search, download and retention work. Story is independently testable.

---

## Phase 9: User Story 7 - Profile changes and email changes reach every workspace (Priority: P3)

**Goal**: Profile changes (name, email, title, photo) and deactivation apply to a person's accounts in every company workspace. Email changes send the "Your Outline sign-in email changed" message. Role and group changes apply only to the connected workspace. Lookups by identifier from any company workspace succeed.

**Independent Test**: Set up two workspaces that share an allowed domain. Change a person's name and email in the connected workspace, confirm both workspaces show the new values and that the new address receives the email-change message. Change the role and confirm only the connected workspace changes.

**Maps to**: spec US7 acceptance scenarios 1 to 6; FR-009, FR-018, FR-021, FR-022, FR-023; `research.md` D10 and D14.

### Tests for User Story 7

- [X] T095 [P] [US7] Add `server/commands/directoryCompanyTeams.test.ts` covering that two workspaces are in one company when they share at least one `TeamDomain` name, and that a workspace sharing none is excluded
- [X] T096 [P] [US7] Add `server/emails/templates/DirectoryEmailChangedEmail.test.tsx` that calls the send path directly and asserts the mailer is not called for a suspended or missing recipient
- [X] T097 [P] [US7] Add cross-workspace cases to `server/routes/scim/scim.test.ts`: a name change reaches both workspaces, an email change collision in any company workspace returns the conflict with no change anywhere, a lookup by another workspace's identifier returns the account, and a username lookup searches the connected workspace first

### Implementation for User Story 7

- [X] T098 [P] [US7] Create `server/commands/directoryCompanyTeams.ts` that returns the teams sharing at least one `TeamDomain` name with the connected workspace (`research.md` D10, `data-model.md` Derived values)
- [X] T099 [US7] Extend `server/commands/directoryProvisionUser.ts` to apply name, title and photo updates to each company workspace's account with the same email (FR-021), while role and group changes stay in the connected workspace (FR-023). Enqueue `UploadUserAvatarTask` per affected account through `afterCommit`
- [X] T100 [US7] Extend `server/commands/directoryProvisionUser.ts` with the email change: update the account email in every company workspace in one transaction, return a conflict and change nothing if another account in any company workspace matches the new email case-insensitively (FR-009, edge case), and send the email-change message through `afterCommit` (FR-018)
- [X] T101 [P] [US7] Create `server/emails/templates/DirectoryEmailChangedEmail.tsx` with the heading "Your Outline sign-in email changed", a **Get started** button and a `beforeSend` that reloads the recipient and returns false when suspended or missing (FR-018)
- [X] T102 [US7] Extend `server/routes/scim/users.ts` so `GET`, `PUT` and `PATCH /Users/:id` accept an identifier from any company workspace (FR-022), and so a username lookup searches the connected workspace first, then the other company workspaces, returning the first match (spec US7 scenario 6)

**Checkpoint**: User Story 7 complete. Multi-workspace profile and deactivation changes work, and role changes stay isolated. Story is independently testable.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Conformance, feature switch, quality gates and quickstart validation across stories

- [X] T103 Complete the SCIM conformance suite in `server/routes/scim/scim.test.ts` with one case per supported request shape for Okta, Microsoft Entra ID, OneLogin and JumpCloud (spec §Assumptions, FR-005, SC-004 repository part)
- [X] T104 [P] Add a test that `DIRECTORY_SYNC_ENABLED=false` removes the plugin registration and the Settings entry, and that the `/scim/v2` routes return 404, in `plugins/directory-sync/server/index.test.ts` and `server/routes/scim/scim.test.ts`
- [X] T105 [P] Add a test that turning Directory Sync off stops all provisioning requests with a 401 and leaves account state and roles unchanged in `server/commands/directoryConnectionToggle.test.ts`
- [X] T106 Add JSDoc (description, `@param`, `@return`, `@throws` where applicable) to every new exported function and class across `server/` and `plugins/directory-sync/`
- [X] T107 Run `yarn test server/routes/scim/scim.test.ts`, `yarn test server/commands/directory` and `yarn test plugins/directory-sync` and fix failures
- [X] T108 Run `yarn lint`, `yarn format` and `yarn tsc` and fix all reported issues
- [ ] T109 Run the quickstart validation in `specs/001-directory-sync-scim/quickstart.md` sections 1 to 12 against a local checkout and record results in the completion report
- [X] T110 Confirm no new Markdown files were created outside `specs/` (`AGENTS.md`), and that the plugin has no README

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies, can start immediately
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories.
- **User Stories (Phase 3 to 9)**: Depend on Foundational. US1 is the MVP. US2 and US3 are also P1 and cover the two headline promises (G1 and G2), so they are the first release gate after US1.
- **Polish (Final Phase)**: Depends on the stories being complete

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. No dependency on other stories.
- **US2 (P1)**: Starts after Foundational. Uses US1's token and connection, and the role calculator from Foundational.
- **US3 (P1)**: Starts after Foundational. Uses US2's `directoryProvisionUser` account model for reactivation, and the welcome email from US2.
- **US4 (P2)**: Starts after Foundational. Its role re-evaluation uses `directoryRoleCalculator`. Group pushes reuse the SCIM router.
- **US5 (P2)**: Starts after Foundational. Uses the settings RPCs from US1.
- **US6 (P2)**: Starts after Foundational. Its log is written by the recorder from Foundational, so it can be tested with any story's requests.
- **US7 (P3)**: Depends on US2 (`directoryProvisionUser`) and US3 (suspension across workspaces).

### Within Each User Story

- Tests are written before the implementation they cover
- Models before commands, commands before routes, routes before client
- Story complete before moving to the next priority

### Parallel Opportunities

- Setup tasks T001 to T006 can run in parallel
- Foundational model tasks T009 to T013 and T015 can run in parallel after T007 and T008
- Within a story, tasks marked [P] touch different files and can run in parallel
- Once Foundational completes, US1 to US6 can proceed in parallel by different developers. US7 waits for US2 and US3.

---

## Parallel Example: User Story 2

```bash
# Tests for User Story 2 together:
Task: "server/commands/directoryProvisionUser.test.ts (T037)"
Task: "server/commands/directoryWelcomeLink.test.ts (T038)"
Task: "server/emails/templates/DirectoryWelcomeEmail.test.tsx (T039)"

# Independent implementation files together:
Task: "server/emails/templates/DirectoryWelcomeEmail.tsx (T045)"
Task: "server/presenters/scimUser.ts (T046)"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Enable the feature, generate a token, call `ServiceProviderConfig`, and confirm the log entry
5. Demo the connection test

### Recommended first release gate

1. MVP (US1)
2. Add US2 and US3, which carry the joiner and leaver promises (G1 and G2), and validate each independently
3. Add US4, US5 and US6 for roles, helpdesk access and troubleshooting
4. Add US7 for multi-workspace behavior, then Polish

### Incremental Delivery

1. Setup and Foundational give the foundation
2. Each story adds value without breaking earlier stories
3. Polish runs after the stories are complete

---

## Notes

- [P] tasks touch different files and have no dependency on an incomplete task
- [Story] labels map each task to its user story for traceability
- Each user story is independently completable and testable
- Verify tests fail before implementing
- Commit after each task or logical group
- Out of repository: the cloud plan and rollout flag that set `directorySyncAvailable` (`research.md` D12, open item), and the four identity providers' connection tests and published SCIM test suites (SC-004). These are not tasks in this file and need the cloud team and provider test accounts.
- Open product confirmation: the reading of G2 versus FR-020 in spec §Assumptions. This task list follows FR-020.
- Avoid: vague tasks, same-file conflicts, and cross-story dependencies that break independence
