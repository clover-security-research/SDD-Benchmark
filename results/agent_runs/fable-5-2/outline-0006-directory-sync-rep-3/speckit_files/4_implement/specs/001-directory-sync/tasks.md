---

description: "Task list for Directory Sync (SCIM 2.0 provisioning)"
---

# Tasks: Directory Sync (SCIM 2.0 provisioning)

**Input**: Design documents from `/specs/001-directory-sync/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/scim-api.md, contracts/management-api.md, quickstart.md

**Tests**: Included. The plan (research R23, quickstart "Automated checks") and `AGENTS.md` require collocated Vitest coverage for isolation, redaction, deactivation, token lifecycle, role resolution and directory manager abilities. Within each story, write the test tasks first and confirm they fail before implementing.

**Organization**: Tasks are grouped by user story. Stories 1, 2 and 3 are all P1 in spec.md. Story 3 (connecting a directory) is placed first among them because the spec states "nothing else works until a connection exists" and plan.md "Delivery order" builds it first.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US6, numbered as in spec.md)
- Every description names the exact file path

## Path Conventions

- Monorepo: `server/` (Koa API, workers), `app/` (React client), `shared/` (types used by both)
- Tests are collocated as `*.test.ts` beside the file they cover. No new test directory is created
- Migrations are generated with `yarn sequelize migration:create --name=<name>`, which creates `server/migrations/<timestamp>-<name>.js`
- Abbreviations used below: "R7" means decision R7 in research.md, "FR-016" means that requirement in spec.md, "scim-api.md" and "management-api.md" are the files in `specs/001-directory-sync/contracts/`
- Field constraints are defined once in data-model.md and are cited as `Entity.field`. Tasks do not repeat them
- `AGENTS.md` applies to every task: no `any`, avoid type assertions, named exports, JSDoc on every exported member, curly braces on every `if`, early returns, no hand-edited translation files, no new Markdown files outside `specs/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Shared types and configuration that both server and client compile against

- [X] T001 [P] Add `PlanFeature.DirectorySync` to `shared/types/plans.ts` and confirm in `shared/utils/PlanHelper.test.ts` that Business and Enterprise include it and Community does not (R21)
- [X] T002 [P] Add `TeamPreference.DirectorySync` (boolean) to `shared/types/team.ts` and its default `false` to `TeamPreferenceDefaults` in `shared/constants.ts`, per data-model.md "Team (`teams`)"
- [X] T003 [P] Add the `DirectoryIdp` enum (values from data-model.md `DirectoryConnection.idp`) and the `SuspensionSource` enum (values from data-model.md `User.suspensionSource`) to `shared/types/user.ts`, exported through `shared/types/index.ts` if that barrel lists the file
- [X] T004 [P] Add `DirectorySyncValidation` to `shared/validations.ts` with the limits used across the feature: token prefix `ol_scim_` and random length 38 (R3), request body limit 1 MB and list page maximum 100 (R4), `maxRoleSyncIssues` from data-model.md `DirectoryConnection.roleSyncIssues`, `maxSubjects` from data-model.md `DirectorySyncLog.subjects`, response truncation threshold from data-model.md `DirectorySyncLog.responseBody`, export cap 10,000 and retention 30 days (R14), previous-token validity one hour (R3)
- [X] T005 [P] Add `DIRECTORY_SYNC_AVAILABILITY` (`all` default, `flagged`, `off`) with validation and JSDoc to `server/env.ts`, and a commented entry to `.env.sample` (R21)
- [X] T006 [P] Add `AuthenticationType.SCIM = "scim"` and the new event names of R17 (`directoryConnections.enable`, `.disable`, `.update`, `.rotate_token`, `.revoke_token`, `directoryRoleMappings.create`, `.update`, `.delete`, `users.grant_directory_manager`, `users.revoke_directory_manager`) as typed events in the `Event` union in `server/types.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, availability rule, abilities, audit attribution and test factories that every story builds on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Migrations

- [X] T007 Generate and write `server/migrations/<timestamp>-create-directory-connections.js` creating `directory_connections` with the columns, nullability, defaults, foreign keys and unique indexes defined in data-model.md for `DirectoryConnection.id`, `DirectoryConnection.teamId`, `DirectoryConnection.idp`, `DirectoryConnection.tokenHash`, `DirectoryConnection.tokenLast4`, `DirectoryConnection.tokenCreatedAt`, `DirectoryConnection.tokenCreatedById`, `DirectoryConnection.previousTokenHash`, `DirectoryConnection.previousTokenExpiresAt`, `DirectoryConnection.defaultRole`, `DirectoryConnection.allowAdminRole`, `DirectoryConnection.lastRequestAt`, `DirectoryConnection.lastRoleSyncAt`, `DirectoryConnection.roleSyncIssues`, `DirectoryConnection.createdById`, `DirectoryConnection.createdAt` and `DirectoryConnection.updatedAt`, with a working `down`
- [X] T008 Generate and write `server/migrations/<timestamp>-add-directory-columns-to-users.js` adding the columns defined in data-model.md for `User.externalId`, `User.directoryConnectionId`, `User.directoryManagedAt`, `User.directoryRole`, `User.title`, `User.suspensionSource` and `User.isDirectoryManager` (depends on T007 for the foreign key)
- [X] T009 Generate and write `server/migrations/<timestamp>-add-directory-connection-to-groups.js` adding the column defined in data-model.md for `Group.directoryConnectionId` (depends on T007)
- [X] T010 Generate and write `server/migrations/<timestamp>-create-directory-role-mappings.js` creating `directory_role_mappings` as defined in data-model.md for `DirectoryRoleMapping.id`, `DirectoryRoleMapping.teamId`, `DirectoryRoleMapping.directoryConnectionId`, `DirectoryRoleMapping.groupId`, `DirectoryRoleMapping.role`, `DirectoryRoleMapping.createdById`, `DirectoryRoleMapping.createdAt` and `DirectoryRoleMapping.updatedAt` (depends on T007)
- [X] T011 Generate and write `server/migrations/<timestamp>-create-directory-group-members.js` creating `directory_group_members` as defined in data-model.md for `DirectoryGroupMember.id`, `DirectoryGroupMember.groupId`, `DirectoryGroupMember.userId` and `DirectoryGroupMember.createdAt`, with the two indexes listed under that entity
- [X] T012 Generate and write `server/migrations/<timestamp>-create-directory-sync-logs.js` creating `directory_sync_logs` as defined in data-model.md for `DirectorySyncLog.id`, `DirectorySyncLog.teamId`, `DirectorySyncLog.directoryConnectionId`, `DirectorySyncLog.method`, `DirectorySyncLog.path`, `DirectorySyncLog.query`, `DirectorySyncLog.resourceType`, `DirectorySyncLog.status`, `DirectorySyncLog.durationMs`, `DirectorySyncLog.requestHeaders`, `DirectorySyncLog.requestBody`, `DirectorySyncLog.responseBody`, `DirectorySyncLog.flags`, `DirectorySyncLog.subjects` and `DirectorySyncLog.createdAt`, with the four indexes listed under that entity (no `updatedAt`) (depends on T007)
- [X] T013 Generate and write `server/migrations/<timestamp>-add-directory-indexes-to-users-and-groups.js` creating, with `CREATE INDEX CONCURRENTLY` outside a transaction, the partial indexes listed in data-model.md under "User (`users`)" and "Group (`groups`)" (depends on T008, T009), then run `yarn db:migrate` and confirm every migration from T007 to T013 applies and rolls back

### Models

- [X] T014 Create `server/models/DirectoryConnection.ts` with the attributes of T007, associations to `Team`, creator and token creator, the model validator required by data-model.md `DirectoryConnection.defaultRole`, changeset exclusion (`@SkipChangeset`) for data-model.md `DirectoryConnection.tokenHash`, `DirectoryConnection.previousTokenHash` and `DirectoryConnection.lastRequestAt`, and register it in `server/models/index.ts`
- [X] T015 [P] Create `server/models/DirectoryRoleMapping.ts` with the attributes of T010, associations to `Team`, `DirectoryConnection`, `Group` and creator, and a validator that enforces the same-connection rule of data-model.md `DirectoryRoleMapping.groupId`
- [X] T016 [P] Create `server/models/DirectoryGroupMember.ts` with the attributes of T011, associations to `Group` and `User`, and a validator that enforces the same-team rule of data-model.md `DirectoryGroupMember.userId`
- [X] T017 [P] Create `server/models/DirectorySyncLog.ts` with the attributes of T012 (`updatedAt` disabled), associations to `Team` and `DirectoryConnection`, and typed JSON attributes that are replaced, never mutated in place
- [X] T018 Register the models from T015, T016 and T017 in `server/models/index.ts` (after T014)
- [X] T019 Add the columns of T008 to `server/models/User.ts` with the types and length limits of data-model.md `User.externalId`, `User.directoryConnectionId`, `User.directoryManagedAt`, `User.directoryRole`, `User.title`, `User.suspensionSource` and `User.isDirectoryManager`, the `directoryConnection` association, and getters `isDirectoryLinked` and `isSuspendedByDirectory` (legacy null source on a suspended row reads as `admin`)
- [X] T020 [P] Add the column of T009 to `server/models/Group.ts` per data-model.md `Group.directoryConnectionId`, with the `directoryConnection` association and an `isDirectoryOwned` getter
- [X] T021 [P] Add `TeamFlag.DirectorySync` to `server/models/Team.ts` per data-model.md "Team (`teams`)"
- [X] T022 Update `insertEvent` in `server/models/base/Model.ts` so a create with `AuthenticationType.SCIM` records `actorId: null` instead of falling back to the created user's id, and carries `data.directoryConnectionId` (R17), with a case in `server/models/base/Model.test.ts`
- [X] T023 [P] Update `server/presenters/event.ts` so an event with no actor is presented with `actor: null` and its `authType`, and add a case to `server/routes/api/events/events.test.ts` showing an audit entry with `authType: "scim"` and no actor is listed without error (FR-039)

### Availability, abilities and test support

- [X] T024 Add `isDirectorySyncAvailable(team)` (R21: `off`, `flagged` with `TeamFlag.DirectorySync`, plan entitlement only when cloud hosted), `isDirectorySyncEnabled(team)` (available and `TeamPreference.DirectorySync` on, R19) and `isDirectoryManager(actor)` (active, role Member or Admin, `isDirectoryManager` set, R18) to `server/policies/utils.ts`
- [X] T025 Create `server/policies/directorySync.ts` defining the Team abilities `configureDirectorySync` and `manageDirectorySync` exactly as in the abilities table of management-api.md, plus `read`, `update` and `delete` on `DirectoryRoleMapping` and `read` on `DirectorySyncLog` scoped to the actor's team, and register the file in `server/policies/index.ts` (depends on T024)
- [X] T026 [P] Write `server/policies/directorySync.test.ts` covering admins, directory managers, ordinary members, viewers, guests, suspended managers, managers when sync is off, and every value of `DIRECTORY_SYNC_AVAILABILITY` (depends on T025)
- [X] T027 Add `buildDirectoryConnection`, `buildDirectoryRoleMapping`, `buildDirectoryGroupMember`, `buildDirectorySyncLog`, and options on `buildUser` and `buildGroup` for linked people and directory-owned groups to `server/test/factories.ts`
- [X] T028 [P] Write `server/models/DirectoryConnection.test.ts` covering the validator of data-model.md `DirectoryConnection.defaultRole`, the uniqueness of data-model.md `DirectoryConnection.teamId`, and that token hashes never appear in a changeset (reload the row to verify)
- [X] T029 [P] Confirm in `server/commands/teamPermanentDeleter.ts` that the four new tables are removed with the team (cascade or explicit delete as that file does for others), with a case in `server/commands/teamPermanentDeleter.test.ts` (data-model.md "Removal and retention")

**Checkpoint**: Schema, models, abilities and factories exist. User story work can begin

---

## Phase 3: User Story 3 - Connecting a directory (Priority: P1) 🎯 MVP part 1

**Goal**: An admin turns Directory sync on, picks the IdP and generates a token shown once. The provisioning address at `/scim/v2` authenticates that token, answers discovery documents, enforces limits and records each authenticated request with credentials removed

**Independent Test**: Turn the feature on, generate a token, call `GET /scim/v2/ServiceProviderConfig` with it and get `200`. Call with a wrong token and get the fixed `401` with nothing logged. Reload settings and confirm only the last four characters are shown (quickstart scenario 1)

### Tests for User Story 3 ⚠️

> Write these tests first and confirm they fail before implementation

- [X] T030 [P] [US3] Write `server/utils/DirectorySyncRedactor.test.ts`: header rules, nested body keys in any case with underscores or hyphens, PATCH operations whose `path` names a secret attribute, path-less object values, query keys, literal token replacement anywhere in the entry, and that non-credential content is unchanged (R14, FR-036)
- [X] T031 [P] [US3] Write `server/routes/scim/middlewares/scimAuth.test.ts`: missing, malformed, unknown, expired previous and revoked tokens all return one identical `401` body; a valid current token and an unexpired previous token pass; sync off, team suspended and feature unavailable return `401`; `DIRECTORY_SYNC_AVAILABILITY=off` returns `404`; an API key is refused; more than 10 failures a minute from one IP returns `429` with `Retry-After`; the per-token limit returns `429` (R3, R4)
- [X] T032 [P] [US3] Write `server/routes/scim/discovery.test.ts`: `ServiceProviderConfig`, `ResourceTypes`, `ResourceTypes/{id}`, `Schemas`, `Schemas/{id}` match the Discovery table of scim-api.md, respond as `application/scim+json`, and require the token
- [X] T033 [P] [US3] Write `server/routes/scim/index.test.ts`: bodies over the limit return `413` while reading, malformed JSON returns `400 invalidSyntax`, multipart is refused, unknown paths return a SCIM `404`, and each authenticated request produces exactly one `directory_sync_logs` row after the response with redacted `Authorization` (reload the row), while unauthenticated requests produce none (R4, R14, FR-035)
- [X] T034 [P] [US3] Write `server/routes/api/directorySync/directorySync.test.ts` for `directorySync.info`, `.enable`, `.disable`, `.update` (`idp` only at this stage), `.rotateToken` and `.revokePreviousToken`: abilities per management-api.md, API-key and OAuth authentication refused on every route, token returned once and absent from `info`, previous token valid for one hour then refused, immediate revoke, disable clears both tokens and keeps `externalId` links, audit events written with the acting person, a provisioning token is refused by `/api/auth.info`, and `teams.update` refuses the Directory sync preference

### Implementation for User Story 3

- [X] T035 [US3] Add token lifecycle methods to `server/models/DirectoryConnection.ts`: `rotateToken(ctx)` returning the plain value once, `revokePreviousToken(ctx)`, `clearTokens(ctx)` and static `findByToken(token)`, implementing the state transitions and authentication lookup of data-model.md "DirectoryConnection" over `DirectoryConnection.tokenHash`, `DirectoryConnection.tokenLast4`, `DirectoryConnection.tokenCreatedAt`, `DirectoryConnection.tokenCreatedById`, `DirectoryConnection.previousTokenHash` and `DirectoryConnection.previousTokenExpiresAt`, using `randomString` from `shared/random.ts`, `hash()` from `server/utils/crypto.ts` and the format in `DirectorySyncValidation` (R3); extend `server/models/DirectoryConnection.test.ts` with each transition
- [X] T036 [P] [US3] Create `server/utils/scim/errors.ts` with a `ScimError` class hierarchy and a serializer producing `urn:ietf:params:scim:api:messages:2.0:Error` bodies for every row of the Errors table in scim-api.md, including the single fixed `401` body, with `server/utils/scim/errors.test.ts`
- [X] T037 [P] [US3] Create `server/utils/DirectorySyncRedactor.ts` implementing the header, body, query and literal-token rules of R14 with the marker `[REDACTED]`, returning new objects rather than mutating input (makes T030 pass)
- [X] T038 [US3] Create `server/routes/scim/middlewares/scimAuth.ts`: installation availability check, failed-authentication throttle by IP on `Redis.ephemeralClient`, `DirectoryConnection.findByToken`, team and `isDirectorySyncEnabled` checks, uniform `401`, then `ctx.state` populated with the connection, team and a `createContext({ authType: AuthenticationType.SCIM, ip })` carrying `directoryConnectionId` (R4, R5, R17) (depends on T035, T036)
- [X] T039 [P] [US3] Create `server/routes/scim/middlewares/scimRateLimit.ts` applying 50 requests per second keyed on the token hash through `rate-limiter-flexible` on `Redis.ephemeralClient`, honoring `env.RATE_LIMITER_ENABLED`, answering `429` with `Retry-After: 1` (R4, FR-009)
- [X] T040 [US3] Create `server/routes/scim/middlewares/scimLog.ts`: capture method, path, query, headers, request body, response body, status and duration; derive `resourceType`; collect flags from `ctx.state.scimFlags`; extract lowercased emails and identifiers from path, query and body into `subjects`; redact with `DirectorySyncRedactor`; apply the truncation and size rules of data-model.md `DirectorySyncLog.query`, `DirectorySyncLog.requestHeaders`, `DirectorySyncLog.requestBody`, `DirectorySyncLog.responseBody`, `DirectorySyncLog.flags` and `DirectorySyncLog.subjects`; insert on `ctx.res` `finish` without awaiting; on failure log and `Metrics.increment("scim.log.write_failed")`; update data-model.md `DirectoryConnection.lastRequestAt` at the frequency that field defines (R14) (depends on T037, T038)
- [X] T041 [US3] Create `server/routes/scim/index.ts`: Koa application with the request path of plan.md "Request path for `/scim/v2`" (availability `404`, JSON-only body parser with the 1 MB limit and no multipart, `scimAuth`, `scimRateLimit`, `scimLog`, SCIM error handler, router, SCIM `404` fallback), plus `Metrics.increment("scim.request", { status, idp, resource })`, `Metrics.timing("scim.request.duration")` and one `Logger.info("scim", …)` line per request containing only method, route template, status, duration, team id and connection id (R22, FR-040) (depends on T038, T039, T040)
- [X] T042 [US3] Create `server/routes/scim/discovery.ts` with the five discovery routes of scim-api.md, including the `urn:ietf:params:scim:schemas:extension:outline:2.0:User` schema and `meta.location` built from `env.URL`, and register it in `server/routes/scim/index.ts` (R20)
- [X] T043 [US3] Mount the SCIM application with `mount("/scim/v2", scim)` beside `/mcp` and before CSRF token attachment in `server/services/web.ts` (R1)
- [X] T044 [P] [US3] Create `server/test/ScimHelper.ts` beside `server/test/McpHelper.ts` with helpers that build an enabled connection with a plain token, send authenticated SCIM requests, and produce Okta, Entra ID, JumpCloud and OneLogin shaped user and group payloads including each IdP's quirks from R20 (R23)
- [X] T045 [P] [US3] Create `server/presenters/directoryConnection.ts` returning exactly the connection and overview fields listed for `directorySync.info` in management-api.md, never data-model.md `DirectoryConnection.tokenHash` or `DirectoryConnection.previousTokenHash`, and export it from `server/presenters/index.ts`
- [X] T046 [US3] Create `server/routes/api/directorySync/schema.ts` with zod schemas for `directorySync.info`, `.enable`, `.disable`, `.update`, `.rotateToken` and `.revokePreviousToken`, validating `idp` against data-model.md `DirectoryConnection.idp`
- [X] T047 [US3] Create `server/routes/api/directorySync/directorySync.ts` and `server/routes/api/directorySync/index.ts` implementing `directorySync.info` (with overview counts: linked people, directory-owned groups, last request time, entries with status 400 or above in the last 24 hours), `.enable`, `.disable` (preference and both tokens cleared in one transaction, links kept, R19), `.update` (`idp`), `.rotateToken` (rate limited) and `.revokePreviousToken`, each with `auth({ type: AuthenticationType.APP })`, the abilities of management-api.md, a transaction, and the audit events of R17; register the router in `server/routes/api/index.ts` (depends on T035, T045, T046)
- [X] T048 [P] [US3] Refuse `TeamPreference.DirectorySync` in the `teams.update` schema in `server/routes/api/teams/schema.ts` so the preference changes only through `directorySync.enable` and `.disable`, with a case in `server/routes/api/teams/teams.test.ts` (R19)
- [X] T049 [P] [US3] Expose `directorySyncAvailable` and the `configureDirectorySync` and `manageDirectorySync` policies through `server/presenters/team.ts` and the team policy serialization used by `auth.info`, per the "`auth.info`" row of management-api.md
- [X] T050 [P] [US3] Create `app/models/DirectoryConnection.ts` and `app/stores/DirectoryConnectionsStore.ts` (fetch info, enable, disable, update, rotate token, revoke previous token; the plain token is returned to the caller and never stored on the model), register the store in `app/stores/RootStore.ts`, and add `directorySyncAvailable` to `app/models/Team.ts`
- [X] T051 [US3] Add the **Directory sync** switch for admins to `app/scenes/Settings/Authentication.tsx`, shown only when the feature is available, calling enable and disable through the store with a confirmation before turning off that states every token stops working (depends on T050)
- [X] T052 [P] [US3] Create `app/scenes/Settings/components/DirectoryTokenDialog.tsx` showing the new token exactly once with a **Copy** button and a statement that it cannot be shown again
- [X] T053 [US3] Create `app/scenes/Settings/components/DirectorySyncSetup.tsx`: IdP picker, provisioning address with **Copy**, **Generate token**, last four characters and creation time of the current token, and after a rotation the earlier token's expiry with **Revoke now** (Setup row of management-api.md) (depends on T050, T052)
- [X] T054 [P] [US3] Create `app/scenes/Settings/components/DirectorySyncOverview.tsx` showing people provisioned, groups, time of the last request and errors in the last 24 hours (FR-033)
- [X] T055 [US3] Create `app/scenes/Settings/DirectorySync.tsx` with **Overview** and **Setup** tabs using `app/components/Tabs`, and add the lazy-loaded "Directory sync" entry to `app/hooks/useSettingsConfig.ts`, enabled by the `manageDirectorySync` policy and hidden when the feature is unavailable or off (depends on T053, T054)

**Checkpoint**: A directory can be connected and its test call appears in `directory_sync_logs`

---

## Phase 4: User Story 1 - Leavers lose all access in one step (Priority: P1) 🎯 MVP part 2

**Goal**: A deactivation from the IdP (`PATCH` or `PUT` with `active: false`, or `DELETE`) suspends the account, ends sessions and live editing, and removes the person's API keys and connected-app authorizations in the same transaction. Reactivation applies only to directory suspensions and restores no credential

**Independent Test**: With a connection and a linked person (built with `buildUser` options from T027, or linked by `PUT` once Story 2 exists) who has a session, an API key and an OAuth authorization, send a deactivation and confirm none of the three works, the account and documents remain, and after `active: true` the old credentials stay refused (quickstart scenario 3)

### Tests for User Story 1 ⚠️

- [X] T056 [P] [US1] Write `server/commands/directoryUserSuspender.test.ts`: suspension fields and source set, `jwtSecret` rotated, API keys and OAuth authentications deleted with per-item events, an existing JWT, API key and OAuth token refused by `server/middlewares/authentication.ts` and still refused after reactivation, admin-suspended account keeps source `admin`, `active: true` does not lift an admin suspension, last active admin refused with nothing changed, group memberships untouched (FR-025), "integrations stopped" email scheduled only after commit and only when credentials existed, welcome email scheduled on reactivation (reload models to verify)
- [X] T057 [P] [US1] Write `server/routes/scim/users.test.ts` (deactivation part): `GET /Users/{id}` for managed and unmanaged accounts; `PATCH` with `active` as boolean and as `"False"`/`"false"`, with and without `path`, operation names in any case; `PUT` with `active: false`; `DELETE` returning `204` with the account and its documents still present and a later `GET` showing `active: false`; `active: true` on an admin-suspended account returning `200` with `active: false`; last-admin deactivation returning `400 invalidValue`; ids that are malformed, unknown or from another workspace all returning the identical `404` body
- [X] T058 [P] [US1] Extend `server/routes/api/users/users.test.ts` and `server/policies/user.test.ts`: `users.suspend` records source `admin`, `users.activate` clears it, `users.activate` is refused for a directory-suspended person while sync is on and allowed when off, and `users.list`/`users.info` expose `suspendedByDirectory`, `suspendedAt`, `isDirectoryManaged`, `title` and `isDirectoryManager` only to admins and directory managers

### Implementation for User Story 1

- [X] T059 [P] [US1] Create `server/utils/scim/loaders.ts` with `DirectoryUsers.find(teamId, id)` and list helpers that always put `teamId` in the `where` clause, treat a non-UUID id as not found, and throw the uniform SCIM `404` (R5)
- [X] T060 [P] [US1] Create `server/utils/scim/patch.ts` normalizing PATCH requests into a flat attribute change set: operation names in any case, operations with a path, path-less operations with an object value, value paths such as `emails[type eq "work"].value`, and booleans sent as strings, with `server/utils/scim/patch.test.ts` using the IdP payloads from `server/test/ScimHelper.ts` (R20)
- [X] T061 [P] [US1] Create `server/utils/scim/serializers.ts` with `presentScimUser` mapping an account to the Users resource table of scim-api.md (`active` from suspension, one `work` primary email, `meta.location` from `env.URL`, never `password`) and support for `attributes` and `excludedAttributes` trimming
- [X] T062 [US1] Create `server/routes/scim/schema.ts` with zod schemas for the user `PUT` and `PATCH` bodies that strip `password` before any handler or log flag sees it (FR-007), coerce `active`, and bound string lengths with data-model.md `User.externalId` and `User.title`
- [X] T063 [P] [US1] Create `server/emails/templates/DirectoryIntegrationsStoppedEmail.tsx` (category `Authentication`) listing each stopped API key and connected app by name, type and last used, with no secret, hash or last four characters (FR-017, R15)
- [X] T064 [P] [US1] Create `server/emails/templates/DirectoryWelcomeEmail.tsx` (category `Authentication`) with a **Get started** button linking only to `team.url`, containing no token, code or session material (FR-026, R15), with `server/emails/templates/DirectoryWelcomeEmail.test.ts` asserting the rendered link is the bare workspace URL
- [X] T065 [US1] Create `server/commands/directoryUserSuspender.ts` with `suspend` and `reactivate` implementing R7 and R8 and the "Suspension states" diagram of data-model.md: one transaction, user row locked with `LOCK.NO_KEY_UPDATE` and `lock.of`, data-model.md `User.suspensionSource` set and cleared, `jwtSecret` rotated, API keys and OAuth authentications deleted one by one with context, emails from T063 and T064 scheduled non-fatally from `afterCommit` (makes T056 pass) (depends on T063, T064)
- [X] T066 [US1] Create `server/routes/scim/users.ts` with `GET /Users/{id}`, `PATCH /Users/{id}`, `PUT /Users/{id}` and `DELETE /Users/{id}` handling the `active` attribute through `directoryUserSuspender`, translating the `User.checkRoleChange` last-admin error to `400 invalidValue`, recording `Metrics.timing("scim.deactivation.duration")` from request start to commit, and answering with the resulting state; register it in `server/routes/scim/index.ts` (depends on T059, T060, T061, T062, T065)
- [X] T067 [US1] Update `users.suspend` and `users.activate` in `server/routes/api/users/users.ts` to set and clear data-model.md `User.suspensionSource`, and add the `activate` rule to `server/policies/user.ts` refusing a directory-suspended person while sync is on (R8)
- [X] T068 [US1] Update `server/presenters/user.ts` to add `isDirectoryManaged`, `suspendedByDirectory`, `suspendedAt`, `title` and `isDirectoryManager` for admins and directory managers only, per data-model.md "User (`users`)" derived fields and the `users.list` row of management-api.md
- [X] T069 [P] [US1] Add `isDirectoryManaged`, `suspendedByDirectory`, `suspendedAt`, `title` and `isDirectoryManager` fields to `app/models/User.ts`
- [X] T070 [US1] Show "Suspended by {IdP}" with the suspension time in `app/scenes/Settings/components/UsersTable.tsx`, reading the IdP name from the connection store, and hide the activate action for those people while sync is on in `app/menus/UserMenu.tsx` (depends on T069)

**Checkpoint**: Deactivation removes every form of access and is visible in the member list

---

## Phase 5: User Story 2 - Joiners have an account before day one (Priority: P1) 🎯 MVP part 3

**Goal**: A create from the IdP links the existing account with that email or creates a new one with name, email, title, photo and role, marks it directory-managed and sends a welcome email. Lookups, profile updates and email changes work for every supported IdP shape

**Independent Test**: `POST /scim/v2/Users` with a new address creates one account with a welcome email logged; repeating it with the address in different letter case returns the same id; a `userName` that differs from the email returns `400 invalidValue` (quickstart scenario 2)

### Tests for User Story 2 ⚠️

- [X] T071 [P] [US2] Write `server/utils/scim/filter.test.ts`: the four user filters and two group filters of FR-002 parse, values with quotes and mixed case are handled, and every other expression (`co`, `sw`, `and`, `or`, unknown attributes, unquoted values, trailing input) is refused as `invalidFilter`
- [X] T072 [P] [US2] Write `server/commands/directoryUserProvisioner.test.ts`: create, link by email ignoring case, idempotent repeat with the same `externalId`, conflict on a different or already-used `externalId`, link by id of an unmanaged account, `userName` and primary email mismatch, first email used when none is primary, email outside allowed domains, two concurrent creates for one email yielding one account, email change with both notices scheduled after commit, Admin email change refused with `mutability` and flag `admin_email_protected` while `allowAdminRole` is off (R10), `https` photo scheduled and other schemes ignored, welcome email for created but not for linked accounts, events recorded with `authType: "scim"` and no actor
- [X] T073 [P] [US2] Extend `server/routes/scim/users.test.ts` (provisioning part): `POST` returning `201` for create and link; `GET /Users` with each supported filter, `startIndex`, `count` capped at 100, `attributes` and `excludedAttributes`; unsupported filter returning `400 invalidFilter`; `PUT` and `PATCH` updating name (formatted, or given plus family), `displayName`, `title` and email; a `password` attribute accepted and absent from the response, the database and the stored log row; payloads from all four IdPs in `server/test/ScimHelper.ts`; a filter by an email that exists only in another workspace returning an empty list; `POST` for a person previously deactivated by the directory linking by email and applying `active`

### Implementation for User Story 2

- [X] T074 [P] [US2] Create `server/utils/scim/filter.ts` with an anchored parser for exactly the expressions of FR-002 that returns a typed `{ attribute, value }` and throws `invalidFilter` otherwise (R2) (makes T071 pass)
- [X] T075 [P] [US2] Create `server/emails/templates/DirectoryEmailChangedEmail.tsx` (category `Authentication`) headed "Your Outline sign-in email changed", sent to the new address with no sign-in link (FR-027, R15)
- [X] T076 [US2] Create `server/commands/directoryUserProvisioner.ts` implementing R9, R10, R15 and R16: transaction-scoped advisory lock through `server/storage/LockHelper.ts` on team and lowercased email, match on `lower(email)` and `teamId`, link by setting data-model.md `User.externalId`, `User.directoryConnectionId` and `User.directoryManagedAt`, create with `lastActiveAt = null` and the connection's data-model.md `DirectoryConnection.defaultRole`, the validation rules under "Validation from the requirements" in data-model.md, profile updates to name and data-model.md `User.title`, immediate email change with `DirectoryEmailChangedEmail` to the new address and the existing `EmailUpdatedEmail` to the old one, `UploadUserAvatarTask` for `https` photos, and `DirectoryWelcomeEmail` for created accounts, all background work scheduled non-fatally from `afterCommit` (makes T072 pass) (depends on T075)
- [X] T077 [US2] Extend `server/routes/scim/schema.ts` with the user `POST` body and list query schemas (`filter`, `startIndex`, `count`, `attributes`, `excludedAttributes` validated as in R4), accepting and ignoring unknown attributes and the enterprise extension
- [X] T078 [US2] Extend `server/routes/scim/users.ts` with `POST /Users` and `GET /Users` (list with filter, paging and `ListResponse` envelope), and route profile attributes and linking of unmanaged accounts in `PUT` and `PATCH` through `directoryUserProvisioner` in the same transaction as any `active` change, mapping uniqueness errors to `409 uniqueness` and pushing flags to `ctx.state.scimFlags` (depends on T074, T076, T077)
- [X] T079 [P] [US2] Create `app/scenes/Settings/components/DirectoryManagedBadge.tsx` rendering "Managed by {IdP}" from the connection store, and show it with the job title for managed people in `app/scenes/Settings/components/UsersTable.tsx`, deriving per-row state from fields already on the row model

**Checkpoint**: Stories 3, 1 and 2 together are the minimum useful product: the directory can add and remove people

---

## Phase 6: User Story 4 - Groups and roles come from the directory (Priority: P2)

**Goal**: Pushed groups become directory-owned Outline groups whose membership only the IdP changes. Roles follow the IdP's explicit role, then role mapping, then the default role, with Admin granted only when an admin allows it. Managed people and groups are read-only in Outline

**Independent Test**: Push a group with two members, map it to Viewer, and confirm both become Viewers within a minute and the group cannot be renamed or edited in Outline. Remove one member and confirm their role is the default when the answer arrives (quickstart scenario 4)

### Tests for User Story 4 ⚠️

- [X] T080 [P] [US4] Write `server/utils/DirectoryRoleResolver.test.ts` as a table over explicit role, mapped roles (highest wins), default role, Admin with the switch on and off (flag `admin_not_allowed`), Guest not permitted (flag `guest_not_allowed`), and an existing Admin kept while the switch is off (R11, FR-020, FR-021)
- [X] T081 [P] [US4] Write `server/commands/directoryGroupSyncer.test.ts`: create beside a same-named Outline group, duplicate directory name conflict, name over `GroupValidation.maxNameLength` refused, add, remove and replace of members with per-item events, member from another workspace refused as `invalidValue`, guest members present in `directory_group_members` and absent from `group_users`, projection corrected when a role changes to or from Guest, roles of affected members re-evaluated in the same transaction, delete removing mappings and re-evaluating former members, and a 1,000-member change completing in one call (reload to verify)
- [X] T082 [P] [US4] Write `server/routes/scim/groups.test.ts`: every row of the Groups operations table in scim-api.md, `members` omitted from lists unless requested, `members[value eq "…"]` removal, Outline-created groups and another workspace's groups never returned, matched or changed (identical `404`), `displayName eq` and `id eq` filters, and sign-in-time `external_groups` rows in the same workspace left untouched
- [X] T083 [P] [US4] Write `server/queues/tasks/DirectoryRoleSyncTask.test.ts`: only people whose role differs are updated, last-admin failure leaves that person unchanged and records `last_admin_protected` in `roleSyncIssues` capped per data-model.md `DirectoryConnection.roleSyncIssues`, `lastRoleSyncAt` set, one audit event written (reload the connection to verify)
- [X] T084 [P] [US4] Write `server/routes/api/directorySync/directoryRoleMappings.test.ts`: list, create, update and delete with the abilities of management-api.md, Admin rules and `allowAdminRole` refused for directory managers, `defaultRole: "admin"` refused for everyone, group from another workspace or not directory-owned refused, one rule per group, audit events with the acting person, role sync scheduled after commit, API-key authentication refused
- [X] T085 [P] [US4] Extend `server/routes/api/groups/groups.test.ts`, `server/policies/group.test.ts`, `server/routes/api/users/users.test.ts` and `server/policies/user.test.ts`: `groups.update` (name, description), `groups.delete`, `groups.add_user`, `groups.remove_user` and `groups.update_user` refused for directory-owned groups while sync is on and allowed when off; icon and color still editable; `users.update` (name), `users.updateEmail` and `users.update_role` refused for managed people while sync is on; admins can still suspend anyone; manual group names stay unique among manual groups only

### Implementation for User Story 4

- [X] T086 [US4] Scope the `isUniqueNameInTeam` validator in `server/models/Group.ts` as described under "Group (`groups`)" in data-model.md for `Group.directoryConnectionId`, keeping the existing behavior for sign-in-time `externalId` groups (R13)
- [X] T087 [P] [US4] Create `server/utils/DirectoryRoleResolver.ts` as a pure `resolve` function returning `{ role, flags }` per R11, reading data-model.md `User.directoryRole`, `DirectoryRoleMapping.role`, `DirectoryConnection.defaultRole` and `DirectoryConnection.allowAdminRole` (makes T080 pass)
- [X] T088 [US4] Create `server/commands/directoryRoleApplier.ts` that resolves and applies roles for a set of people in a given transaction through `user.updateWithCtx`, catches the last-admin error per person and returns the flag, and keeps `group_users` in step with `directory_group_members` when a role changes to or from Guest, per the invariant under data-model.md "DirectoryGroupMember" (R11, R13) (depends on T087)
- [X] T089 [US4] Create `server/commands/directoryGroupSyncer.ts` with create, rename, member add, remove and replace, and delete, implementing R13: groups scoped by data-model.md `Group.directoryConnectionId`, `createdById` from the connection's creator, members resolved with the scoped loader from `server/utils/scim/loaders.ts`, writes to data-model.md `DirectoryGroupMember.groupId` and `DirectoryGroupMember.userId` with the non-guest projection into `group_users` per item with context, target group row locked, and `directoryRoleApplier` invoked for affected members before commit (makes T081 pass) (depends on T086, T088)
- [X] T090 [US4] Add `presentScimGroup` to `server/utils/scim/serializers.ts`, `DirectoryGroups.find(teamId, connectionId, id)` and list helpers to `server/utils/scim/loaders.ts`, and the group body and query schemas (members capped at 1,000 per request) to `server/routes/scim/schema.ts`
- [X] T091 [US4] Create `server/routes/scim/groups.ts` with the six Groups operations of scim-api.md using `directoryGroupSyncer`, the group filters from `server/utils/scim/filter.ts` and PATCH normalization from `server/utils/scim/patch.ts`, and register it in `server/routes/scim/index.ts` (makes T082 pass) (depends on T089, T090)
- [X] T092 [US4] Extend `server/commands/directoryUserProvisioner.ts`, `server/routes/scim/schema.ts`, `server/utils/scim/serializers.ts` and `server/routes/scim/users.ts` for the `urn:ietf:params:scim:schemas:extension:outline:2.0:User` `role` attribute: validate it against data-model.md `User.directoryRole`, store it, resolve the role with `directoryRoleApplier` on create, link and update, return the account's current role and the read-only `groups` attribute, and push resolver flags to `ctx.state.scimFlags`; add the cases to `server/routes/scim/users.test.ts` (FR-020, Story 4 scenarios 5 and 8)
- [X] T093 [US4] Create `server/queues/tasks/DirectoryRoleSyncTask.ts` implementing R12: batches of 500 managed people, one short transaction per changed person through `directoryRoleApplier`, then write data-model.md `DirectoryConnection.lastRoleSyncAt` and `DirectoryConnection.roleSyncIssues` by replacement and one audit event (makes T083 pass) (depends on T088)
- [X] T094 [P] [US4] Create `server/presenters/directoryRoleMapping.ts` (`id`, `groupId`, group name, `role`) and export it from `server/presenters/index.ts`
- [X] T095 [US4] Create `server/routes/api/directorySync/directoryRoleMappings.ts` with `directoryRoleMappings.list`, `.create`, `.update` and `.delete` per management-api.md, add their zod schemas to `server/routes/api/directorySync/schema.ts`, enforce the admin-only rule of data-model.md `DirectoryRoleMapping.role` through `configureDirectorySync`, write the audit events of R17, schedule `DirectoryRoleSyncTask` non-fatally from `afterCommit`, and register the router in `server/routes/api/directorySync/index.ts` (depends on T093, T094)
- [X] T096 [US4] Extend `directorySync.update` in `server/routes/api/directorySync/directorySync.ts` and its schema in `server/routes/api/directorySync/schema.ts` with `defaultRole` (validated per data-model.md `DirectoryConnection.defaultRole`) and `allowAdminRole` (requires `configureDirectorySync`, data-model.md `DirectoryConnection.allowAdminRole`), scheduling `DirectoryRoleSyncTask` from `afterCommit`, and include `roleSyncIssues` in the overview; add the cases to `server/routes/api/directorySync/directorySync.test.ts`
- [X] T097 [US4] Refuse directory-owned groups while sync is on in the `update` and `delete` rules of `server/policies/group.ts` and in `groups.update` (name and description only), `groups.add_user`, `groups.remove_user` and `groups.update_user` in `server/routes/api/groups/groups.ts`, and add `isDirectoryManaged` to `server/presenters/group.ts` (R13)
- [X] T098 [US4] Refuse name, email and role changes for directory-managed people while sync is on in `server/policies/user.ts` and in `users.update`, `users.updateEmail` and `users.update_role` in `server/routes/api/users/users.ts`, leaving `users.suspend` available to admins (FR-023)
- [X] T099 [P] [US4] Create `app/models/DirectoryRoleMapping.ts` and `app/stores/DirectoryRoleMappingsStore.ts`, register the store in `app/stores/RootStore.ts`, and add `isDirectoryManaged` to `app/models/Group.ts`
- [X] T100 [US4] Create `app/scenes/Settings/components/DirectoryRoleMappingsTable.tsx` and `app/scenes/Settings/components/DirectorySyncRoles.tsx` (default role picker without Admin, mapping list with add, change and remove, the "Allow the directory to grant the Admin role" switch, Admin option and switch disabled for non-admins with an explanation), add the **Roles** tab to `app/scenes/Settings/DirectorySync.tsx`, and list role sync issues in `app/scenes/Settings/components/DirectorySyncOverview.tsx` (depends on T099)
- [X] T101 [P] [US4] Show `DirectoryManagedBadge` and disable rename and member controls with the explanation "managed by {IdP}" for directory-owned groups in `app/scenes/Settings/components/GroupsTable.tsx`, `app/scenes/Settings/GroupMembers.tsx`, `app/scenes/Settings/components/GroupDialogs.tsx`, `app/menus/GroupMenu.tsx` and `app/menus/GroupMemberMenu.tsx`
- [X] T102 [P] [US4] Make name, email and role read-only with the "Managed by {IdP}" label for managed people in `app/menus/UserMenu.tsx` and the role and email actions in `app/actions/definitions/users.tsx`, keeping the suspend action for admins (FR-023)

**Checkpoint**: The directory decides group membership and role, and Outline shows both as managed

---

## Phase 7: User Story 5 - Troubleshooting with the sync log (Priority: P2)

**Goal**: Admins and directory managers list, filter, open and download the redacted sync log, and entries disappear after 30 days

**Independent Test**: Send one valid and one invalid request, find both by filter, open the failed one, download it and confirm neither the token nor a password value appears (quickstart scenario 5)

### Tests for User Story 5 ⚠️

- [X] T103 [P] [US5] Write `server/routes/api/directorySync/directorySyncLogs.test.ts`: `list` newest first with the item shape of management-api.md, each filter alone and all filters combined returning only rows satisfying every condition, `subject` matching ignoring case, `info` returning redacted headers and bodies, `export` returning the `info` shape capped at 10,000, entries of another workspace never returned, members without the ability refused, API-key authentication refused, and no token or password value in any response for a credential-bearing request
- [X] T104 [P] [US5] Write `server/queues/tasks/CleanupDirectorySyncLogsTask.test.ts`: rows older than 30 days deleted in batches, newer rows kept

### Implementation for User Story 5

- [X] T105 [P] [US5] Create `server/presenters/directorySyncLog.ts` with a list shape and a detail shape matching management-api.md "Sync log", and export it from `server/presenters/index.ts`
- [X] T106 [US5] Create `server/routes/api/directorySync/directorySyncLogs.ts` with `directorySyncLogs.list`, `.info` and `.export` (rate limited, JSON attachment, paged internally), add their zod schemas to `server/routes/api/directorySync/schema.ts`, build the `where` clause by intersecting filters with `Op.and` over data-model.md `DirectorySyncLog.status`, `DirectorySyncLog.method`, `DirectorySyncLog.resourceType`, `DirectorySyncLog.subjects` and `DirectorySyncLog.createdAt`, always scoped by `DirectorySyncLog.teamId`, and register the router in `server/routes/api/directorySync/index.ts` (makes T103 pass) (depends on T105)
- [X] T107 [P] [US5] Create `server/queues/tasks/CleanupDirectorySyncLogsTask.ts` as a daily partitioned cron task modeled on `server/queues/tasks/CleanupOldEventsTask.ts`, deleting rows by data-model.md `DirectorySyncLog.createdAt` older than the retention in `DirectorySyncValidation` (FR-038) (makes T104 pass)
- [X] T108 [P] [US5] Create `app/models/DirectorySyncLog.ts` and `app/stores/DirectorySyncLogsStore.ts` (paginated list with filters, detail fetch, export download) and register the store in `app/stores/RootStore.ts`
- [X] T109 [US5] Create `app/scenes/Settings/components/DirectorySyncLogTable.tsx` (time, method, path, status, duration, flags; filters for status class, method, resource type and email or identifier), `app/scenes/Settings/components/DirectorySyncLogDetail.tsx` (request headers and body, response body as shown in the download) and a **Download** action for the current filter, and add the **Log** tab to `app/scenes/Settings/DirectorySync.tsx` (depends on T108)

**Checkpoint**: A failed sync can be found and downloaded without touching the database

---

## Phase 8: User Story 6 - Helpdesk runs it without being admins (Priority: P3)

**Goal**: An admin allows a member to manage directory sync. That person can use Settings → Directory sync, except Admin mappings and the Admin switch, and sees no other admin setting. Token changes are notified to admins

**Independent Test**: Grant the permission to a Member, sign in as them, confirm the Directory sync page works and every other admin setting is unavailable; remove the permission and confirm the page and its routes refuse (quickstart scenario 6)

### Tests for User Story 6 ⚠️

- [X] T110 [P] [US6] Extend `server/routes/api/directorySync/directorySync.test.ts`: `directorySync.addManager` and `.removeManager` are admin-only, require an interactive session, refuse viewers, guests, suspended people and people of another workspace as targets, write `users.grant_directory_manager` and `users.revoke_directory_manager`; a directory manager can call `info`, `update` (`idp`, `defaultRole`), `rotateToken`, `revokePreviousToken`, non-admin mapping routes and log routes, and is refused `enable`, `disable`, `allowAdminRole`, Admin mappings, manager routes and unrelated admin routes such as `teams.update` and `authenticationProviders.update`; `DirectoryTokenChangedEmail` is scheduled to active admins after commit on generate, rotate, revoke and disable
- [X] T111 [P] [US6] Extend `server/models/User.test.ts`: `isDirectoryManager` is cleared in the same transaction when the person is suspended (by an admin or by the directory) or their role drops below Member, and does not return on reactivation or promotion (reload to verify)

### Implementation for User Story 6

- [X] T112 [US6] Add a `@BeforeUpdate` hook to `server/models/User.ts` that clears data-model.md `User.isDirectoryManager` when `suspendedAt` is set or the role drops below Member (R18) (makes T111 pass)
- [X] T113 [P] [US6] Create `server/emails/templates/DirectoryTokenChangedEmail.tsx` (category `Authentication`) telling active admins that a token was generated, rotated or revoked and by whom, containing no token material (R15)
- [X] T114 [US6] Add `directorySync.addManager` and `directorySync.removeManager` to `server/routes/api/directorySync/directorySync.ts` and `server/routes/api/directorySync/schema.ts` per "Directory managers" in management-api.md, and schedule `DirectoryTokenChangedEmail` non-fatally from `afterCommit` in `rotateToken`, `revokePreviousToken` and `disable` (makes T110 pass) (depends on T112, T113)
- [X] T115 [US6] Add `grantDirectoryManager` and `revokeDirectoryManager` to `app/stores/UsersStore.ts`, and add the **Allow managing directory sync** and its removal counterpart as admin-only row actions in `app/actions/definitions/users.tsx` and `app/menus/UserMenu.tsx`, with a confirmation dialog stating that the permission controls who has accounts and what roles they hold (Story 6 scenario 1)
- [X] T116 [US6] Verify and adjust `app/hooks/useSettingsConfig.ts` and `app/scenes/Settings/DirectorySync.tsx` so a directory manager who is not an admin sees the Directory sync entry and no other admin-only entry, and the page redirects away when the `manageDirectorySync` policy is lost (Story 6 scenarios 2 and 4)

**Checkpoint**: All six stories work independently

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Hardening matrices, operations and final validation across stories (plan.md delivery step 7)

- [X] T117 [P] Write `server/routes/scim/isolation.test.ts`: with two workspaces each holding a connection, run every SCIM route with workspace A's token against workspace B's person ids, group ids, emails, `externalId` values and member values, asserting `404`, empty lists or `400 invalidValue` identical to the answers for values that never existed, and that nothing in B changed after reload (SC-005, R5)
- [X] T118 [P] Write `server/routes/scim/redaction.test.ts`: credential-bearing create, replace and patch requests in each IdP's shape from `server/test/ScimHelper.ts`, asserting on the reloaded `directory_sync_logs` rows and on `directorySyncLogs.export` output that no token or password value occurs and the marker is present (SC-006)
- [X] T119 [P] Add cases to `server/middlewares/authentication.test.ts` and `server/routes/scim/middlewares/scimAuth.test.ts` proving a provisioning token never authenticates against `/api` and an API key or OAuth token never authenticates against `/scim/v2` (plan.md security properties)
- [X] T120 [P] Add a case to `server/routes/scim/index.test.ts` asserting the operational log line and metric tags for a request carry no header value, body, query value or token (R22, FR-040)
- [X] T121 [P] Review `server/queues/processors/UserSuspendedProcessor.ts`, `server/queues/processors/WebsocketsProcessor.ts` and `server/queues/processors/CollaborationAuthorizationProcessor.ts` for code that assumes an event actor exists, fix any such assumption, and add a SCIM-context suspension case to `server/queues/processors/WebsocketsProcessor.test.ts` (plan.md Risks)
- [X] T122 Measure a 1,000-member `PATCH /Groups/{id}` and a 9,000-person role sync locally using `server/test/ScimHelper.ts` payloads, and tune the batch size in `server/commands/directoryGroupSyncer.ts` and `server/queues/tasks/DirectoryRoleSyncTask.ts` if either exceeds the request timeout or one minute (SC-004, SC-008)
- [X] T123 Run `yarn tsc`, `yarn lint` and `yarn format`, and fix every finding in the files touched by this feature under `server/`, `app/` and `shared/`
- [X] T124 Run each test file listed under "Automated checks" in `specs/001-directory-sync/quickstart.md` plus the files added by T117 to T120, and fix failures
- [ ] T125 Walk through manual scenarios 1 to 8 of `specs/001-directory-sync/quickstart.md` against a local instance and fix any deviation from the expected results
- [X] T126 Run the load check of `specs/001-directory-sync/quickstart.md` ("Load check") and record the `scim.deactivation.duration` median and 99th percentile against SC-001 and SC-004 in the pull request description
- [ ] T127 Before general availability, run the IdP validation suites listed in `specs/001-directory-sync/quickstart.md` ("IdP validation suites") against a deployed instance and record the outcome in the pull request description (SC-003, outside the automated suite)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks every story
- **US3 (Phase 3)**: Depends on Foundational
- **US1 (Phase 4)** and **US2 (Phase 5)**: Depend on US3 for the `/scim/v2` application, authentication and `ScimHelper`
- **US4 (Phase 6)**: Depends on US1 and US2 (spec.md: "Depends on Stories 1–3")
- **US5 (Phase 7)**: Depends on US3 only (log rows are written from Phase 3)
- **US6 (Phase 8)**: Depends on US3. Its tests for mapping and log routes need US4 and US5
- **Polish (Phase 9)**: Depends on every story that is being shipped

### User Story Dependencies

```text
Setup ─▶ Foundational ─▶ US3 ─┬─▶ US1 ─┬─▶ US4 ─┐
                              ├─▶ US2 ─┘        ├─▶ US6 ─▶ Polish
                              └─▶ US5 ──────────┘
```

- **US1 and US2** both edit `server/routes/scim/users.ts`, `server/routes/scim/schema.ts` and `server/routes/scim/users.test.ts`. US1 creates them and US2 extends them, so run US1's T062 and T066 before US2's T077 and T078. Everything else in the two stories is independent
- **US1** is testable without US2 by building linked people with the factories from T027
- **US4** adds role resolution on top of US2's provisioner (T092); until then new accounts take the connection's default role

### Within Each User Story

- Tests are written first and fail before implementation
- Utilities and templates, then commands, then routes, then presenters, then client model and store, then screens
- Tasks that edit the same file run in ID order

### Parallel Opportunities

- Phase 1: T001 to T006 all in parallel
- Phase 2: migrations T007 to T013 in ID order, because their timestamps set the order in which they run; models T015, T016, T017, T020, T021 in parallel; T023, T026, T028, T029 in parallel
- Phase 3: all tests T030 to T034 in parallel; T036, T037, T039, T044, T045 in parallel; client tasks T050, T052, T054 in parallel with the server work
- Phase 4: T056 to T058 in parallel; T059, T060, T061, T063, T064, T069 in parallel
- Phase 5: T071 to T073 in parallel; T074, T075, T079 in parallel
- Phase 6: T080 to T085 in parallel; T087, T094, T099, T101, T102 in parallel
- Phase 7: T103, T104 in parallel; T105, T107, T108 in parallel. The whole phase can run alongside Phases 4 to 6
- Phase 8: T110, T111 in parallel; T113 in parallel with T112
- Phase 9: T117 to T121 in parallel

---

## Parallel Example: User Story 3

```bash
# Launch all tests for User Story 3 together:
Task: "Write server/utils/DirectorySyncRedactor.test.ts"
Task: "Write server/routes/scim/middlewares/scimAuth.test.ts"
Task: "Write server/routes/scim/discovery.test.ts"
Task: "Write server/routes/scim/index.test.ts"
Task: "Write server/routes/api/directorySync/directorySync.test.ts"

# Launch independent building blocks together:
Task: "Create server/utils/scim/errors.ts"
Task: "Create server/utils/DirectorySyncRedactor.ts"
Task: "Create server/routes/scim/middlewares/scimRateLimit.ts"
Task: "Create server/test/ScimHelper.ts"
Task: "Create server/presenters/directoryConnection.ts"
```

## Parallel Example: User Story 1

```bash
Task: "Create server/utils/scim/loaders.ts"
Task: "Create server/utils/scim/patch.ts"
Task: "Create server/utils/scim/serializers.ts"
Task: "Create server/emails/templates/DirectoryIntegrationsStoppedEmail.tsx"
Task: "Create server/emails/templates/DirectoryWelcomeEmail.tsx"
Task: "Add directory fields to app/models/User.ts"
```

## Parallel Example: User Story 2

```bash
Task: "Create server/utils/scim/filter.ts"
Task: "Create server/emails/templates/DirectoryEmailChangedEmail.tsx"
Task: "Create app/scenes/Settings/components/DirectoryManagedBadge.tsx"
```

## Parallel Example: User Story 4

```bash
Task: "Create server/utils/DirectoryRoleResolver.ts"
Task: "Create server/presenters/directoryRoleMapping.ts"
Task: "Create app/models/DirectoryRoleMapping.ts and app/stores/DirectoryRoleMappingsStore.ts"
Task: "Disable group controls in app/scenes/Settings/components/GroupsTable.tsx and related files"
Task: "Make managed people read-only in app/menus/UserMenu.tsx"
```

## Parallel Example: User Story 5

```bash
Task: "Create server/presenters/directorySyncLog.ts"
Task: "Create server/queues/tasks/CleanupDirectorySyncLogsTask.ts"
Task: "Create app/models/DirectorySyncLog.ts and app/stores/DirectorySyncLogsStore.ts"
```

## Parallel Example: User Story 6

```bash
Task: "Extend server/routes/api/directorySync/directorySync.test.ts"
Task: "Extend server/models/User.test.ts"
Task: "Create server/emails/templates/DirectoryTokenChangedEmail.tsx"
```

---

## Implementation Strategy

### MVP First (Stories 3, 1 and 2)

spec.md gives Stories 1, 2 and 3 the same priority and calls Stories 1 and 2 together "the minimum useful product", with Story 3 as their precondition.

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: US3. **Validate**: quickstart scenario 1
4. Complete Phase 4: US1. **Validate**: quickstart scenario 3 using factory-linked people
5. Complete Phase 5: US2. **Validate**: quickstart scenarios 2 and 3 end to end
6. Run T117 to T119 (isolation, redaction, token separation) before any external exposure, even for the MVP
7. Release to design partners with `DIRECTORY_SYNC_AVAILABILITY=flagged`

### Incremental Delivery

1. MVP as above
2. Add US4 (groups and roles) → quickstart scenario 4
3. Add US5 (sync log screens) → quickstart scenario 5. Can be built in parallel with US1, US2 and US4
4. Add US6 (helpdesk) → quickstart scenario 6
5. Polish, load check and IdP validation suites before general availability

### Parallel Team Strategy

1. Everyone: Setup and Foundational
2. Then US3 with one server and one client developer
3. After US3: developer A on US1 then US4 server work, developer B on US2 then US4 client work, developer C on US5 then US6

---

## Notes

- [P] tasks touch different files and have no dependency on an unfinished task
- Each story ends at a checkpoint where it can be validated on its own
- Commit after each task or logical group
- Reload models in tests to verify persistence instead of trusting in-memory state (`AGENTS.md`)
- Server test files that use `vi.mock` or `vi.resetModules` start with `// @vitest-isolate true`

### Decisions recorded during task generation

Nobody was available to answer questions, so these were decided here.

1. **Tests are included.** spec.md does not ask for TDD in so many words, but research R23 lists required coverage, quickstart.md names the test files, and `AGENTS.md` requires collocated tests.
2. **Story order among the three P1 stories is US3, US1, US2.** They share a priority, and US3 is the stated precondition of the others. Story numbers are kept as in spec.md.
3. **The constitution is not applied.** `.specify/memory/constitution.md` is still the unfilled template, so, as in plan.md, `AGENTS.md` supplies the binding rules.
4. **No extension hooks ran.** `.specify/extensions.yml` does not exist.
5. **`DirectoryWelcomeEmail` is built in US1 (T064)** because reactivation needs it (FR-026) and US1 precedes US2, which reuses it for created accounts.
6. **`DirectoryTokenChangedEmail` is built in US6 (T113, T114)**, following plan.md delivery step 6 and spec Story 6 scenario 5. Token changes are audited from US3 onward.
7. **Log entries are written with `subjects`, flags and truncation from US3 (T040)**, so entries created before the Log screens exist are already filterable.
8. **Audit trail label.** plan.md lists an Events settings scene for the "Directory sync" actor label, but this tree has no audit-trail screen in `app/`. T023 makes the events presenter return a null actor with `authType: "scim"`, which is what any audit-trail consumer needs to show that label. No client screen is created for it.
9. **Scoped loaders live in `server/utils/scim/loaders.ts`** (T059). plan.md names `server/utils/scim/` for SCIM helpers without listing this file.
10. **Saved list answers are not built** (R6), so there is no cache task and no hit-rate metric.

### Decisions recorded during implementation

Nobody was available to answer questions, so these were decided while implementing.

1. **Checklist gate.** `checklists/requirements.md` was 16 of 16 checked, so implementation proceeded. No extension hooks ran because `.specify/extensions.yml` does not exist.
2. **Group abilities (T097).** `update` on a directory-owned group stays allowed so icon, color and mention settings remain editable. Two new abilities, `updateName` and `updateMembers`, refuse directory-owned groups while sync is on, and `delete` refuses them. `groups.update` checks `updateName` only when the name or description changes.
3. **User abilities (T098).** New abilities `updateName` and `updateEmail` refuse directory-managed people. `promote` and `demote` refuse them, which covers `users.update_role`. `readDirectoryDetails` decides who receives the directory fields in the user presenter.
4. **Presenter fields.** `isDirectoryManaged` on people and groups reports the link to a connection. The client combines it with the workspace preference, so turning sync off makes everything editable without refetching people and groups.
5. **Same-workspace rules of `DirectoryGroupMember` and `DirectoryRoleMapping`** are enforced in `@BeforeCreate` and `@BeforeSave` hooks, not model `validate`, because the check has to read inside the transaction. The group syncer uses `bulkCreate` after resolving members with a workspace-scoped query.
6. **Email change notices (T076).** The provisioner schedules `DirectoryEmailChangedEmail` to the new address. The notice to the old address comes from the existing `UserUpdatedProcessor`, which already reacts to an email change in `users.update`.
7. **`teams.update` (T048).** The preferences schema is already a strict object, so the Directory sync key is refused without listing it. A comment and tests record that this is deliberate.
8. **Admin role while the switch is off.** A mapped or explicit Admin falls through to the next rule and the request is flagged `admin_not_allowed`. A person who is already Admin keeps the role.
9. **Body handling in `/scim/v2`.** A body that is not JSON is answered `400 invalidSyntax`. The body is read after authentication and inside the log middleware, so nothing is read for a refused token and an authenticated request that fails while its body is read is still logged (FR-035). A `429` from the per-token limit is answered before the log and is not logged.
10. **Management answers.** `directorySync.info` returns `data: null` when no connection exists. `directorySyncLogs.export` returns the JSON array itself as the attachment `directory-sync-log.json`. An id of another workspace is refused by policy with the same `403` as any id the person may not use.
11. **Webhooks.** Directory sync configuration events (`directoryConnections.*`, `directoryRoleMappings.*`, `users.grant_directory_manager`, `users.revoke_directory_manager`) are not delivered to webhook subscriptions.
12. **Events without an actor (T121).** `events.list` with `auditLog` now includes actorless entries with `authType: "scim"`. Events written from a directory context for models without a `teamId` take the workspace from the connection. `GroupUserNotificationsTask` sends no notification for directory-owned groups or actorless events. The static type `BaseEvent.actorId` was left as `string`, because widening it touches many unrelated consumers.
13. **Guest role.** Guest is offered as a default role and in mappings in the client, since the resolver and applier support it. Where the plan has no guests or the email is on a workspace domain, the person keeps their role and the request is flagged `guest_not_allowed`.
14. **Per-token rate limit.** The 50 requests per second of R4 are measured over a 10 second window (`DirectorySyncValidation.rateLimitWindowSeconds`), found necessary by T126: with a one second window, a client sending steadily at the limit had 4.6% of its requests refused.
15. **Client menus.** This tree builds the user and group menus from action definitions and hooks (`app/actions/definitions/users.tsx`, `app/hooks/useUserMenuActions.tsx`, `app/hooks/useGroupUserMenuActions.tsx`), so the changes T070, T101, T102 and T115 name for `app/menus/*` were made there.

### Results recorded during implementation

- **T122.** 1,000-member `PATCH /Groups/{id}`: 5.1 s to add, 3.9 s to remove. `DirectoryRoleSyncTask` over 9,000 managed people: 31.8 s when every role changes, 0.5 s when none does. Batch size stays 500.
- **T123, T124.** `yarn tsc`, `yarn lint` (no errors) and `yarn format` are clean, `yarn build` succeeds, and the server and plugin suites (5,719 tests), the client and shared suites (2,740 tests) pass. The whole server suite needs `--maxWorkers` capped locally so it does not exceed the Postgres connection limit.
- **T126.** Local replay with 9,000 linked people for 180 s at 50 requests per second through the test server (filtered `GET /Users`, paged `GET /Groups`, 100 deactivations): no `5xx`. `scim.deactivation.duration` median 53 ms, 99th percentile 432 ms. Sending at exactly the configured ceiling, 56 of 9,000 requests (0.6%) were answered `429` with `Retry-After: 1`. The cycle SC-004 describes (9,000 people every 40 minutes) is about 4 requests per second. There is no pull request in this step, so the figures are recorded here.
- **T125 is not ticked.** The server side of scenarios 1 to 8 is exercised over HTTP by the automated suites (`server/routes/scim/*.test.ts`, `server/routes/api/directorySync/*.test.ts`). The settings screens were type-checked, linted and built, but not walked through in a browser: this environment has no browser.
- **T127 is not ticked.** The IdP validation suites need a deployed instance and accounts with Okta, Microsoft Entra ID, JumpCloud and OneLogin, which are not available here. It remains a step before general availability.
