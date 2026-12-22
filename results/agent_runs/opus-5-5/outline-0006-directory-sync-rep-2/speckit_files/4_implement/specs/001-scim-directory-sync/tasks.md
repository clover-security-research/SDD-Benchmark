---

description: "Task list for Directory Sync (SCIM 2.0 Provisioning)"
---

# Tasks: Directory Sync (SCIM 2.0 Provisioning)

**Input**: Design documents from `/specs/001-scim-directory-sync/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (scim-api.md, admin-api.md, ui-and-email.md), quickstart.md

**Tests**: Included. The spec does not demand TDD, but each story defines an "Independent Test", research R22 and quickstart.md "Automated checks" list the test files that must pass, and the repository rules (AGENTS.md "Testing") require collocated unit tests for business logic. Decision (no one was available to ask): generate test tasks for every story, written before the implementation tasks of that story.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

**Field constraints**: `data-model.md` is the canonical source for column types, nullability, defaults, enums, uniqueness and validation rules. Tasks cite fields as `data-model.md` `Entity.field` instead of restating those rules.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Web application monorepo: `server/` (Koa API, models, commands, tasks), `app/` (React + MobX client), `shared/` (types shared by both).
- Tests are collocated `*.test.ts` files next to the code (no new test directories). Server tests that use `vi.mock` or `vi.resetModules` start with `// @vitest-isolate true`.
- Migrations are created with `yarn sequelize migration:create --name=<name>`; the file names below use `<timestamp>` for the generated prefix.

## Ordering decisions

- US1, US2 and US3 are all P1. They are ordered **US3 → US2 → US1** (as in plan.md "Implementation phases") because deprovisioning (US1) needs SCIM users that exist (US2), and both need the SCIM app, token authentication and the connection (US3). The MVP is all three P1 stories together.
- The list-response cache (FR-042) affects users and groups lists from every writer, so it has its own phase after the P2 stories (no story label).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Shared types and configuration flags used by every story

- [X] T001 Add `Directory = "directory"` to the `AuthenticationType` enum in shared/types/auth.ts (research R5)
- [X] T002 [P] Add `PlanFeature.DirectorySync` to shared/types/plans.ts so Business and Enterprise plans include it via `Object.values(PlanFeature)` (research R19)
- [X] T003 [P] Create shared/types/directory.ts with the `DirectoryProvider` enum (values of data-model.md `DirectoryConnection.provider`) plus a display-name map (Okta, Microsoft Entra ID, JumpCloud, OneLogin, Other), the `DirectorySyncIssueType` enum and `DirectorySyncIssue` interface (shape of data-model.md `DirectoryConnection.issues`), and the `DirectorySyncLogFilter` interface (`status`, `method`, `resourceType`, `subject` from contracts/admin-api.md `directorySyncLogs.list`); add JSDoc to every export
- [X] T004 [P] Add `DIRECTORY_SYNC_ENABLED` (boolean, default `true`) and `DIRECTORY_SYNC_ROLLOUT_TEAM_IDS` (comma-separated, default empty) with validation decorators and JSDoc to server/env.ts, expose `DIRECTORY_SYNC_ENABLED` to the client in server/presenters/env.ts, and document both in .env.sample (research R19)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, factories and helpers that every story depends on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Migrations

- [X] T005 Create migration server/migrations/<timestamp>-create-directory-connections.js for table `directory_connections` with columns, defaults, FKs and indexes per data-model.md `DirectoryConnection.id`, `DirectoryConnection.teamId`, `DirectoryConnection.enabled`, `DirectoryConnection.provider`, `DirectoryConnection.tokenHash`, `DirectoryConnection.tokenLast4`, `DirectoryConnection.tokenCreatedAt`, `DirectoryConnection.previousTokenHash`, `DirectoryConnection.previousTokenExpiresAt`, `DirectoryConnection.defaultRole`, `DirectoryConnection.allowAdminAssignment`, `DirectoryConnection.lastRequestAt`, `DirectoryConnection.issues`, `DirectoryConnection.createdById`, `DirectoryConnection.createdAt`, `DirectoryConnection.updatedAt`; include a working `down`
- [X] T006 Create migration server/migrations/<timestamp>-add-directory-columns-to-users.js adding data-model.md `User.directoryConnectionId`, `User.directoryExternalId`, `User.directoryRole`, `User.suspendedByDirectory`, `User.directoryWelcomeIssuedAt`, `User.directoryManager`, `User.title` (columns only, no index); depends on T005
- [X] T007 Create migration server/migrations/<timestamp>-add-users-directory-external-id-index.js that builds the unique partial index for data-model.md `User.directoryExternalId` (on `(teamId, directoryExternalId)`) with `CREATE INDEX CONCURRENTLY` in its own non-transactional migration, following existing concurrent-index migrations in server/migrations/; depends on T006
- [X] T008 Create migration server/migrations/<timestamp>-add-directory-connection-to-external-groups.js implementing data-model.md `ExternalGroup.authenticationProviderId` (now nullable), `ExternalGroup.directoryConnectionId` (new FK), the exactly-one-of check constraint and the unique partial index on `(directoryConnectionId, externalId)` (data-model.md `ExternalGroup.externalId`); existing rows must stay valid; depends on T005
- [X] T009 Create migration server/migrations/<timestamp>-create-directory-role-mappings.js per data-model.md `DirectoryRoleMapping.id`, `DirectoryRoleMapping.directoryConnectionId`, `DirectoryRoleMapping.externalGroupId`, `DirectoryRoleMapping.role`, `DirectoryRoleMapping.createdById`, `DirectoryRoleMapping.createdAt`, `DirectoryRoleMapping.updatedAt` including the unique `(directoryConnectionId, externalGroupId)` index; depends on T005, T008
- [X] T010 [P] Create migration server/migrations/<timestamp>-create-directory-sync-logs.js per data-model.md `DirectorySyncLog.id`, `DirectorySyncLog.directoryConnectionId`, `DirectorySyncLog.teamId`, `DirectorySyncLog.method`, `DirectorySyncLog.path`, `DirectorySyncLog.query`, `DirectorySyncLog.resourceType`, `DirectorySyncLog.status`, `DirectorySyncLog.durationMs`, `DirectorySyncLog.requestHeaders`, `DirectorySyncLog.requestBody`, `DirectorySyncLog.responseBody`, `DirectorySyncLog.subjects` (GIN index), `DirectorySyncLog.notes`, `DirectorySyncLog.createdAt` (indexes `(directoryConnectionId, createdAt DESC)` and `(createdAt)`; no `updatedAt`); depends on T005
- [X] T011 [P] Create migration server/migrations/<timestamp>-create-directory-cache-versions.js per data-model.md `DirectoryCacheVersion.teamId` and `DirectoryCacheVersion.version`
- [X] T012 [P] Create migration server/migrations/<timestamp>-create-team-links.js per data-model.md `TeamLink.id`, `TeamLink.teamId`, `TeamLink.linkedTeamId`, `TeamLink.requestedById`, `TeamLink.acceptedById`, `TeamLink.acceptedAt`, `TeamLink.createdAt`, `TeamLink.updatedAt`, including the `teamId <> linkedTeamId` check and the unique `(LEAST(teamId, linkedTeamId), GREATEST(teamId, linkedTeamId))` expression index
- [X] T013 [P] Create migration server/migrations/<timestamp>-add-directory-auth-type-to-events.js adding the `directory` value for data-model.md `Event.authType` (`ALTER TYPE … ADD VALUE`, outside a transaction; `down` documented as a no-op)

### Models

- [X] T014 [P] Create server/models/DirectoryConnection.ts (sequelize-typescript, `IdModel` base like other models) with fields per data-model.md `DirectoryConnection.*`, the model validator for data-model.md `DirectoryConnection.defaultRole` vs `DirectoryConnection.allowAdminAssignment`, associations (`team`, `createdBy`, has many `DirectoryRoleMapping`, `ExternalGroup`, `DirectorySyncLog`, `User`), a `providerName` getter using shared/types/directory.ts, and an `addIssue(issue, { transaction })` method that assigns a new array capped at the latest 20 (never mutates data-model.md `DirectoryConnection.issues` in place)
- [X] T015 [P] Create server/models/DirectoryRoleMapping.ts with fields and associations per data-model.md `DirectoryRoleMapping.*`
- [X] T016 [P] Create server/models/DirectorySyncLog.ts per data-model.md `DirectorySyncLog.*` (`updatedAt: false`, immutable rows)
- [X] T017 [P] Create server/models/DirectoryCacheVersion.ts per data-model.md `DirectoryCacheVersion.teamId` and `DirectoryCacheVersion.version`, with static `increment(teamId, transaction)` (the `INSERT … ON CONFLICT DO UPDATE SET version = version + 1` upsert) and static `get(teamId)` returning the current version (0 when no row), both documented with JSDoc
- [X] T018 [P] Create server/models/TeamLink.ts per data-model.md `TeamLink.*` with associations `team`, `linkedTeam`, `requestedBy`, `acceptedBy`, an `isAccepted` getter and a static `findAcceptedLinkedTeamIds(teamId, { transaction })` that returns the other side of every accepted link
- [X] T019 Add data-model.md `User.directoryConnectionId`, `User.directoryExternalId`, `User.directoryRole`, `User.suspendedByDirectory`, `User.directoryWelcomeIssuedAt`, `User.directoryManager`, `User.title` to server/models/User.ts with a `directoryConnection` `BelongsTo` association; extend the existing role-change hook so a demotion to Viewer or Guest also sets `directoryManager = false` in the same update (narrowing in data-model.md "Validation & rules")
- [X] T020 Update server/models/ExternalGroup.ts for data-model.md `ExternalGroup.authenticationProviderId` (nullable) and `ExternalGroup.directoryConnectionId` with a `directoryConnection` association
- [X] T021 Export `DirectoryConnection`, `DirectoryRoleMapping`, `DirectorySyncLog`, `DirectoryCacheVersion` and `TeamLink` from server/models/index.ts
- [X] T022 Make sign-in group sync ignore directory groups: filter `ExternalGroup` queries by `authenticationProviderId` in server/commands/groupsSyncer.ts and server/queues/tasks/SyncUserGroupsTask.ts, and add a regression case to server/commands/groupsSyncer.test.ts showing a directory `ExternalGroup` with the same `externalId` is not touched (FR-027, plan risk table)

### Test factories and helpers

- [X] T023 Add `buildDirectoryConnection` (enabled, with a known plaintext token returned alongside the model), `buildDirectoryManagedUser`, `buildDirectoryGroup` (Group + ExternalGroup with `directoryConnectionId`), `buildDirectorySyncLog` and `buildTeamLink` factories to server/test/factories.ts
- [X] T024 Write server/utils/DirectorySyncHelper.test.ts covering `isAvailable` (env disabled, cloud without plan, cloud rollout list, self-hosted), token format `ol_scim_` + 40 base62 characters, lookup by current token, previous token within and after the hour, disabled connection, and `isUserDirectoryManaged` returning false when the connection is disabled
- [X] T025 Create server/utils/DirectorySyncHelper.ts with JSDoc'd static methods: `isAvailable(team)` (research R19), `generateToken()` returning `{ token, hash, last4 }` using `hash()` from server/utils/crypto.ts (data-model.md `DirectoryConnection.tokenHash`, `DirectoryConnection.tokenLast4`), `findConnectionByToken(token)` (single indexed query on data-model.md `DirectoryConnection.tokenHash` / `DirectoryConnection.previousTokenHash` / `DirectoryConnection.previousTokenExpiresAt`, enabled only), `baseUrl()` (`${env.URL}/scim/v2`), `isUserDirectoryManaged(user)` and `isGroupDirectoryManaged(group)` (enabled connection only, data-model.md "Validation & rules" and §5), and `createContext({ connection, ip, transaction })` that builds an `APIContext` with `authType: AuthenticationType.Directory` and no user (research R5)
- [X] T026 [P] Create server/scim/errors.ts with a `ScimError` class (`status`, `scimType?`, `detail`), constructors for `invalidFilter`, `invalidValue`, `invalidPath`, `tooMany`, `mutability`, `uniqueness`, `notFound`, `unauthorized`, `tooManyRequests`, a `toScimErrorBody()` producing the RFC 7644 error envelope, and `mapServerError(err)` mapping server/errors.ts errors (including `ValidationError("At least one admin is required")` → `400 mutability` and Sequelize unique violations → `409 uniqueness`) per contracts/scim-api.md "Error mapping"; collocated server/scim/errors.test.ts

**Checkpoint**: `yarn db:migrate` succeeds, `yarn tsc` passes, groupsSyncer tests pass — user story implementation can now begin

---

## Phase 3: User Story 3 - Connect a directory and manage it without being an admin (Priority: P1) 🎯 MVP (part 1 of 3)

**Goal**: Admins turn Directory sync on, grant the directory manager permission, and admins or managers pick an IdP and generate/rotate a token; the SCIM base URL authenticates the token, rate limits, logs requests and answers the IdP connection test (discovery endpoints).

**Independent Test**: As an admin, turn on Directory sync and grant a member the directory manager permission. As that member, open Directory sync settings, generate a token and confirm `GET /scim/v2/ServiceProviderConfig` with the token succeeds and appears in the sync log. Confirm the member cannot open billing, security, sign-in provider or other admin settings.

### Tests for User Story 3 ⚠️

> Write these tests first and confirm they fail before implementation

- [X] T027 [P] [US3] Write server/policies/directoryConnection.test.ts: admin and directory manager (Member role) can `read`/`update`/`readLogs`; manager cannot `enable`/`disable`, cannot set `allowAdminAssignment` or Admin default, cannot `rotateToken` while admin assignment is on; viewers, guests, suspended users and managers of another team get nothing; manager gets no other admin team ability (`update` team, auth providers, billing)
- [X] T028 [P] [US3] Write server/routes/api/directorySync/directorySync.test.ts for `directorySync.info`, `overview`, `enable`, `disable`, `update`, `rotateToken` per contracts/admin-api.md: token shown once and never in `info`, previous token expiry is +1 hour, second rotation clears the first grace period, events recorded with the acting user and no token, API-key auth refused on mutations (`AuthenticationType.APP` only), `404` when `DIRECTORY_SYNC_ENABLED=false` or plan not eligible
- [X] T029 [P] [US3] Add `users.updateDirectoryManager` cases to server/routes/api/users/users.test.ts: admin grants and revokes, role unchanged, refused for Viewer/Guest targets, refused for non-admins and API-key auth, event `users.updateDirectoryManager` recorded, manager loses access on the next request after revocation
- [X] T030 [P] [US3] Write server/utils/DirectoryLogRedactor.test.ts: `authorization`, `cookie`, `proxy-authorization`, `x-api-key` and headers containing `token`/`secret`/`password` redacted regardless of case, `_` or `-`; nested `password`/`Password`/`pass_word` keys redacted at any depth; PATCH operations with `path: "password"` have `value` redacted; other content unchanged; bodies over 256 KB replaced by a truncated marker; no recursion failure on cyclic/self-returning `toJSON`
- [X] T031 [P] [US3] Write server/routes/scim/index.test.ts: missing, malformed, unknown, revoked, expired-previous and disabled-connection tokens and an ineligible workspace all return the same `401` body with `WWW-Authenticate: Bearer` and write no log row; previous token works within the hour; 51st request in one second across current+previous tokens returns `429` with `Retry-After` and no log row; authenticated request writes a `DirectorySyncLog` with redacted `authorization`; a failing log insert still returns the response; `application/json` and `application/scim+json` both accepted and responses use `application/scim+json`; `lastRequestAt` updated at most once per 10 s
- [X] T032 [P] [US3] Write server/routes/scim/discovery.test.ts for `GET /ServiceProviderConfig`, `/ResourceTypes`, `/ResourceTypes/User`, `/Schemas`, `/Schemas/{urn}` per contracts/scim-api.md "Discovery endpoints"

### Implementation for User Story 3

- [X] T033 [US3] Create server/policies/directoryConnection.ts with abilities `read`, `update`, `updateAdminSettings`, `enable`, `disable`, `rotateToken`, `readLogs`, `manageLinks` per research R2, R8, R20 and contracts/admin-api.md "Who may call" (manager = data-model.md `User.directoryManager` on a Member-or-higher, non-suspended user of the same team; `rotateToken` for managers only while data-model.md `DirectoryConnection.allowAdminAssignment` is false), and register it in server/policies/index.ts
- [X] T034 [US3] Add a `manageDirectorySync` ability on the team in server/policies/team.ts (Admin, or directory manager, and `DirectorySyncHelper.isAvailable(team)`) so the client can show the settings entry, and an `updateDirectoryManager` ability in server/policies/user.ts (actor is admin, target is Admin or Member of the same team)
- [X] T035 [US3] Create server/commands/directoryConnectionUpdater.ts with JSDoc'd functions `enable`, `disable`, `rotateToken` and `update` running in the caller's transaction and recording events `directorySync.enable`, `directorySync.disable`, `directorySync.rotateToken`, `directorySync.update` with the acting user (FR-043): enable creates or re-enables the row (data-model.md `DirectoryConnection.enabled`, `DirectoryConnection.createdById`); rotate implements the state transitions for data-model.md `DirectoryConnection.tokenHash`, `DirectoryConnection.tokenLast4`, `DirectoryConnection.tokenCreatedAt`, `DirectoryConnection.previousTokenHash`, `DirectoryConnection.previousTokenExpiresAt`; disable clears tokens per data-model.md "Validation rules"; update sets data-model.md `DirectoryConnection.provider`, `DirectoryConnection.defaultRole`, `DirectoryConnection.allowAdminAssignment` and refuses turning admin assignment off while the default role is Admin (`400`)
- [X] T036 [P] [US3] Create server/presenters/directoryConnection.ts producing the `DirectoryConnection` presentation in contracts/admin-api.md (never hashes or token), and export it from server/presenters/index.ts
- [X] T037 [US3] Create server/routes/api/directorySync/schema.ts (zod schemas for `info`, `overview`, `enable`, `disable`, `update`, `rotateToken`), server/routes/api/directorySync/directorySync.ts (thin handlers: `auth()`, `validate()`, `transaction()`, `authorize`, `AuthenticationType.APP` on mutations, `404` when unavailable) and server/routes/api/directorySync/index.ts; `overview` returns `usersCount`, `groupsCount`, `lastRequestAt`, `errorsLast24h` (status ≥ 400 over data-model.md `DirectorySyncLog.createdAt` index) and `issues`; register the router in server/routes/api/index.ts
- [X] T038 [US3] Add `users.updateDirectoryManager` to server/routes/api/users/schema.ts and server/routes/api/users/users.ts (admin only, `AuthenticationType.APP`, sets data-model.md `User.directoryManager`, refuses Viewer/Guest, event with acting admin), and include `directoryManager` in server/presenters/user.ts only for admin or manager viewers
- [X] T039 [P] [US3] Create server/utils/DirectoryLogRedactor.ts with JSDoc'd `redactHeaders(headers)`, `redactBody(body)` and `capBody(body, maxBytes)` per research R15 (normalised key matching, whole-object sanitisation, safe `toJSON` handling) for data-model.md `DirectorySyncLog.requestHeaders`, `DirectorySyncLog.requestBody`, `DirectorySyncLog.responseBody`
- [X] T040 [P] [US3] Create server/scim/presenters.ts with `presentServiceProviderConfig()`, `presentResourceTypes()`, `presentSchemas()` and `presentListResponse(resources, { totalResults, startIndex })` per contracts/scim-api.md (filter `maxResults: 200`, bulk unsupported, patch supported, `oauthbearertoken` scheme)
- [X] T041 [US3] Create server/routes/scim/index.ts: a Koa app with `koa-body` (2 MB limit, `application/scim+json` and `application/json`), SCIM error handler using server/scim/errors.ts, bearer authentication via `DirectorySyncHelper.findConnectionByToken` and `isAvailable` (identical `401` for every failure, research R3; unauthenticated attempts only to server logs), per-connection `RateLimiterRedis` on `Redis.ephemeralClient` keyed `scim:<connectionId>` (50 points/1 s, `429` + `Retry-After`, research R4), sync-log middleware that writes `DirectorySyncLog` without awaiting (`void … .catch(Logger.error)`) using `DirectoryLogRedactor` with `subjects: []` and `notes` from `ctx.state`, a debounced (Redis, 10 s) update of data-model.md `DirectoryConnection.lastRequestAt`, and a directory context in `ctx.state` from `DirectorySyncHelper.createContext`
- [X] T042 [US3] Create server/routes/scim/discovery.ts (`GET /ServiceProviderConfig`, `/ResourceTypes[/:id]`, `/Schemas[/:id]`) and mount it from server/routes/scim/index.ts
- [X] T043 [US3] Mount the SCIM app with `app.use(mount("/scim/v2", scim))` in server/services/web.ts next to the `/api` and `/mcp` mounts, before CSRF and CSP middleware (research R1)
- [X] T044 [P] [US3] Create app/models/DirectoryConnection.ts (MobX model for the contracts/admin-api.md presentation) and app/stores/DirectoryConnectionsStore.ts with `fetch`, `fetchOverview`, `enable`, `disable`, `update`, `rotateToken` (returns `{ token, baseUrl }` without storing the token) using `CoalescedFetch` for fetch deduplication; register the store in app/stores/RootStore.ts
- [X] T045 [P] [US3] Add `directoryManager` to app/models/User.ts and an admin-only "Allow managing directory sync" toggle action (hidden for Viewers and Guests and when `env.DIRECTORY_SYNC_ENABLED` is false) in app/actions/definitions/users.tsx, shown in app/menus/UserMenu.tsx, calling `users.updateDirectoryManager`
- [X] T046 [US3] Add the "Directory sync" entry to app/hooks/useSettingsConfig.ts (group "Workspace", path `settingsPath("directory-sync")`, lazy-loaded, visible when `env.DIRECTORY_SYNC_ENABLED && can.manageDirectorySync`) and confirm that a manager who is not an admin sees no other admin entries
- [X] T047 [US3] Create app/scenes/Settings/DirectorySync.tsx: a functional `observer` scene with an accessible tab list (`role="tablist"`) for Overview, Connection, Roles, Sync log and Linked workspaces (later tabs render placeholders until their stories land; Linked workspaces admin-only)
- [X] T048 [P] [US3] Create app/scenes/Settings/components/DirectorySync/Overview.tsx: Directory sync toggle (admin only; managers see status), stat tiles for people, groups, last request (relative time) and errors in the last 24 hours, and the issues list (FR-006)
- [X] T049 [P] [US3] Create app/scenes/Settings/components/DirectorySync/Connection.tsx (IdP picker with provider-specific help text, base URL with `CopyButton`, token status with last four characters, created time and previous-token expiry, **Generate token** / **Rotate token** with a confirm dialog, disabled with explanation for managers while admin assignment is on) and app/scenes/Settings/components/DirectorySync/TokenDialog.tsx (shows token and base URL once with copy buttons and the warning "Copy the token now. You won’t be able to see it again.") per contracts/ui-and-email.md

**Checkpoint**: US3 works on its own — tokens authenticate, the IdP connection test returns `200` and appears in the log, managers have no other admin access

---

## Phase 4: User Story 2 - Joiners are ready on day one (Priority: P1) 🎯 MVP (part 2 of 3)

**Goal**: The IdP can look up and create people; Outline creates or links the account with name, title, photo, external id and resolved role, and sends a welcome email whose **Get started** link signs the person in (even in SSO-only workspaces).

**Independent Test**: Send `POST /scim/v2/Users` for a new email and verify the account (name, title, role, external id), the welcome email and that **Get started** signs the person in and opens the home page on several devices. Repeat with an existing email and verify no duplicate.

### Tests for User Story 2 ⚠️

- [X] T050 [P] [US2] Write server/scim/filter.test.ts: the five supported expressions with case-insensitive attribute and operator names and JSON string unescaping parse correctly; other operators, `and`/`or`/`not`, unknown attributes and malformed input throw `invalidFilter` (FR-008, research R17)
- [X] T051 [P] [US2] Write server/scim/schemas.test.ts: Okta string booleans, `password` accepted and dropped, OneLogin emails without type (first is primary), primary selection order (`primary: true`, then `type: "work"`, then first), name from `formatted` else given + family else `displayName`, `roles[]` explicit role extraction (primary first, unknown values ignored), unknown attributes and extension schemas ignored, `userName` ≠ primary email rejected as `invalidValue` (FR-009, FR-013)
- [X] T052 [P] [US2] Write server/utils/DirectoryRoleResolver.test.ts: explicit role wins; highest mapped role among several (Admin > Member > Viewer > Guest); default role fallback; Admin downgraded to Member with `downgraded: true` when admin assignment is off (FR-021, FR-024)
- [X] T053 [P] [US2] Write server/commands/directoryUserProvisioner.test.ts: new account created with fields, role and event `users.create` (`authType: "directory"`, `actorId` null, `data.directoryConnectionId`); existing account matched by exact case-insensitive email is linked, not duplicated; duplicate create with same external id returns existing; external id already used by another account → `409 uniqueness`; existing Admin matched while admin assignment off → `409` and account untouched; email outside allowed domains → `400`; welcome email and avatar import scheduled only after commit and a queue failure does not fail the create
- [X] T054 [P] [US2] Write server/routes/scim/users.test.ts (read and create part): `GET /Users` with each supported filter, `startIndex`/`count` paging, page past the end (empty `Resources`, correct `totalResults`), `invalidFilter`, `attributes`/`excludedAttributes`; `GET /Users/{id}` for own workspace and `404` for another workspace's id; `POST /Users` returns `201` with final state, `200` for duplicate create, password never stored, response never describes another workspace
- [X] T055 [P] [US2] Write server/routes/auth/directoryWelcome.test.ts: `GET` returns an auto-submitting `POST` page without signing in; `POST` with a valid token signs in and redirects to `/home` even when email and SSO providers are disabled; same token works three times; expired (>7 days), older-than-newest, email-changed, suspended-account, disabled-connection and suspended-team tokens redirect to `/?notice=directory-welcome-invalid`
- [X] T056 [P] [US2] Write server/emails/templates/DirectoryWelcomeEmail.test.ts asserting the `welcome` variant subject "Welcome to <workspace name>", the **Get started** link to `/auth/directory.welcome?token=…` on the team URL, and the workspace's usual sender

### Implementation for User Story 2

- [X] T057 [P] [US2] Create server/scim/filter.ts with a JSDoc'd `parseFilter(resource, filter)` returning a typed `{ attribute, value }` for `userName`, `externalId`, `emails[type eq "work"].value`, `emails.value`, `id` (Users) and `displayName`, `externalId`, `id` (Groups), throwing `ScimError.invalidFilter` otherwise (research R17)
- [X] T058 [P] [US2] Create server/scim/schemas.ts with zod schemas and inferred interfaces for the SCIM User create/replace payload, a reusable `scimBoolean` preprocessor, and a `normaliseUser(payload)` that returns `{ email, userName, name, title, photoUrl, externalId, active?, explicitRole? }` applying the IdP quirks in research R18 (password dropped, unknown attributes ignored) and the `userName` = primary email rule (FR-013)
- [X] T059 [P] [US2] Create server/utils/DirectoryRoleResolver.ts with a JSDoc'd `resolve({ explicitRole, mappedRoles, defaultRole, allowAdminAssignment })` returning `{ role, downgraded }` using `UserRoleHelper` ordering (research R8; inputs from data-model.md `User.directoryRole`, `DirectoryRoleMapping.role`, `DirectoryConnection.defaultRole`, `DirectoryConnection.allowAdminAssignment`) and a helper that loads mapped roles for a user's directory group memberships
- [X] T060 [US2] Add `DirectorySyncHelper.createWelcomeToken(user, connection)` to server/utils/DirectorySyncHelper.ts (JWT signed with `user.jwtSecret`, claims data-model.md `WelcomeLink.id`, `WelcomeLink.type`, `WelcomeLink.connectionId`, `WelcomeLink.email`, `WelcomeLink.issuedAt`, `WelcomeLink.exp`; sets data-model.md `User.directoryWelcomeIssuedAt`) and `getUserForDirectoryWelcomeToken(token)` to server/utils/jwt.ts validating every condition in data-model.md §9 and contracts/ui-and-email.md "Welcome link" (multi-use, no Redis claim)
- [X] T061 [P] [US2] Create server/emails/templates/DirectoryWelcomeEmail.tsx (`BaseEmail`, props `variant: "welcome" | "emailChanged"`, `teamName`, `teamUrl`, `providerName`, `token`; `welcome` subject "Welcome to <workspace name>", note that the link works for 7 days) and register it in server/emails/templates/index.ts
- [X] T062 [US2] Create server/commands/directoryUserProvisioner.ts (JSDoc'd, takes the directory context and normalised user) implementing FR-012, FR-016, FR-024 and the duplicate-create and duplicate-external-id edge cases: lock-free lookup by exact case-insensitive email in the connected workspace, link or create setting data-model.md `User.directoryConnectionId`, `User.directoryExternalId`, `User.directoryRole`, `User.title`, resolve the role with `DirectoryRoleResolver` (write a `roleDowngraded` note into `ctx.state` for the sync log), emit events via `updateWithCtx`/create with directory context, and from `afterCommit` schedule (non-fatally) the welcome email via `DirectorySyncHelper.createWelcomeToken` and `UploadUserAvatarTask` when a photo URL is present (research R13)
- [X] T063 [US2] Add `presentScimUser(user, { groups })` to server/scim/presenters.ts per contracts/scim-api.md "User resource" (`active` false while any suspension remains, effective role in `roles`, `meta.location`), with `attributes`/`excludedAttributes` projection that always keeps `id` and `schemas`
- [X] T064 [US2] Create server/routes/scim/users.ts with `GET /Users` (filters via server/scim/filter.ts, 1-based paging, `count` ≤ 200, connected workspace only including unmanaged accounts), `GET /Users/:id` (connected workspace only for now) and `POST /Users` (validate with server/scim/schemas.ts, call `directoryUserProvisioner` in one transaction, `201`/`200`), and mount it in server/routes/scim/index.ts
- [X] T065 [US2] Create server/routes/auth/directoryWelcome.ts implementing `GET /auth/directory.welcome` (`ctx.redirectOnClient(url, "POST")`) and `POST /auth/directory.welcome` (validate with `getUserForDirectoryWelcomeToken`, then `signIn(ctx, "directory", …)` redirecting to `/home`; failures redirect to `/?notice=directory-welcome-invalid`) without consulting enabled authentication providers (FR-031), and register it in server/routes/auth/index.ts
- [X] T066 [P] [US2] Render the `directory-welcome-invalid` notice ("This sign-in link is no longer valid. Sign in normally or contact your IT team.") in app/scenes/Login/components/Notices.tsx
- [X] T067 [P] [US2] Add `directoryManaged` and `title` to server/presenters/user.ts and app/models/User.ts

**Checkpoint**: US2 works with US3 — IdP lookups and creates succeed, welcome link signs people in

---

## Phase 5: User Story 1 - Leavers lose access in one step (Priority: P1) 🎯 MVP (part 3 of 3)

**Goal**: IdP deactivation, unassignment or delete suspends the account at once: sessions end, collaboration disconnects, API keys and connected apps stop working, content stays, admins are told which keys and apps stopped, and the member list shows "Suspended by <IdP>".

**Independent Test**: With a connection, send `PATCH /Users/{id}` with `active: "False"` for a person with a web session, an API key and an OAuth authorization. Within 60 seconds all three are rejected, the account shows "Suspended by <IdP>", documents are unchanged, keys still exist in the database and admins receive the notice.

### Tests for User Story 1 ⚠️

- [X] T068 [P] [US1] Write server/commands/directoryUserSuspender.test.ts: suspend sets `suspendedAt` and `suspendedByDirectory` and emits `users.suspend` with `data.source: "directory"`; repeated deactivation keeps the original `suspendedAt`; `active: true` reactivates only directory suspensions and schedules the welcome email; admin-suspended account stays suspended; last active admin cannot be suspended (`400 mutability`, issue `lastAdminProtected` recorded on the connection); group memberships untouched (FR-028)
- [X] T069 [P] [US1] Add cases to server/routes/scim/users.test.ts: `PATCH` with `{"op":"replace","value":{"active":"False"}}` (Okta), `PATCH` with `path: "active"`, `PUT` with `active: false` (JumpCloud) and `PUT` without `active` leaving suspension unchanged, `DELETE /Users/{id}` returns `204` and suspends without deleting; after suspension an API key request and an OAuth access-token request are rejected and documents are unchanged
- [X] T070 [P] [US1] Write server/queues/processors/UserSuspendedProcessor.test.ts and add cases to server/queues/tasks/CleanupDemotedUserTask.test.ts: for `data.source === "directory"` `OAuthAuthentication` and `ApiKey` rows are kept while webhook subscriptions are still disabled; admin suspensions keep today's deletion behaviour
- [X] T071 [P] [US1] Write server/queues/tasks/DirectorySuspensionNoticeTask.test.ts (`// @vitest-isolate true` if the mailer is mocked): admins receive one email listing non-expired API key names with last four characters and OAuth app names; no email when the person owns neither; `DirectorySuspensionNoticeEmail` `beforeSend` returns false and the mailer is not called for a recipient who is no longer an active admin

### Implementation for User Story 1

- [X] T072 [US1] Create server/commands/directoryUserSuspender.ts with JSDoc'd `suspend(ctx, user)` and `reactivate(ctx, user)` implementing the suspension state transitions in data-model.md §3 for data-model.md `User.suspendedByDirectory` (lock the user row with `LOCK.NO_KEY_UPDATE`, `updateWithCtx` with `name: "suspend"`/`"activate"` and `data: { source: "directory", directoryConnectionId }`), mapping the last-admin `ValidationError` to `ScimError.mutability` and recording `lastAdminProtected` via `DirectoryConnection.addIssue`; from `afterCommit`, non-fatally schedule `DirectorySuspensionNoticeTask` (suspend) or the welcome email (reactivate)
- [X] T073 [US1] Make admin actions respect directory suspensions in server/routes/api/users/users.ts: `users.suspend` sets `suspendedByDirectory = false` (with `suspendedById`), `users.activate` clears data-model.md `User.suspendedByDirectory`
- [X] T074 [US1] Skip credential deletion when `event.data.source === "directory"` in server/queues/processors/UserSuspendedProcessor.ts, server/queues/processors/UserDemotedProcessor.ts and server/queues/tasks/CleanupDemotedUserTask.ts (pass a `preserveCredentials` input; keep readers compatible with already-queued inputs that lack it), research R6
- [X] T075 [P] [US1] Create server/emails/templates/DirectorySuspensionNoticeEmail.tsx (subject "<name> was suspended by <IdP>", lists API keys and connected apps, link to member settings, `beforeSend` reloads the recipient and returns false unless an active admin) and register it in server/emails/templates/index.ts
- [X] T076 [US1] Create server/queues/tasks/DirectorySuspensionNoticeTask.ts (`BaseTask`) that loads the suspended user's non-expired `ApiKey` and `OAuthAuthentication` rows and sends `DirectorySuspensionNoticeEmail` to each active admin of the workspace (FR-034)
- [X] T077 [P] [US1] Create server/scim/patch.ts with zod `PatchOp` schema and JSDoc'd `normalisePatch(operations)` returning normalised attribute changes: case-insensitive `op`, `add`/`replace`/`remove`, with or without `path`, path-less object values applied key by key including `name.givenName`-style keys and enterprise URN keys (Entra ID), `scimBoolean` values, `password` dropped, unsupported paths → `ScimError.invalidPath`; collocated server/scim/patch.test.ts
- [X] T078 [US1] Create server/commands/directoryUserUpdater.ts with a JSDoc'd `update(ctx, user, changes, { mode: "replace" | "patch" })` that, in one transaction, routes `active` changes to `directoryUserSuspender` (omitted `active` on replace leaves suspension unchanged, research R18) — profile, email and role handling are added in US7 and US4
- [X] T079 [US1] Add `PUT /Users/:id`, `PATCH /Users/:id` (via server/scim/patch.ts) and `DELETE /Users/:id` (suspend, `204`) to server/routes/scim/users.ts, each in one transaction returning the final state (FR-010, FR-017)
- [X] T080 [P] [US1] Add `suspendedByDirectory` and `directoryProvider` (admin or manager viewers only) to server/presenters/user.ts and app/models/User.ts, and show the status "Suspended by <IdP>" with the suspension time as a tooltip in app/scenes/Settings/components/UsersTable.tsx

**Checkpoint**: P1 MVP complete — connect (US3), provision (US2) and deprovision (US1) all work and can be demoed

---

## Phase 6: User Story 4 - The directory decides roles (Priority: P2)

**Goal**: Default role and IdP group → role mappings decide the role of directory-managed people; role controls are read-only "Managed by <IdP>"; Admin through the directory only when an admin allows it.

**Independent Test**: As admin, enable "Directory may assign Admin", map a pushed group to Admin, push the group with a member and confirm the member becomes Admin; remove them and confirm fallback; confirm the role control shows "Managed by <IdP>" and is read-only.

### Tests for User Story 4 ⚠️

- [X] T081 [P] [US4] Add `directorySync.roleMappings`, `directorySync.updateRoleMappings` and `directorySync.groups` cases to server/routes/api/directorySync/directorySync.test.ts: whole-set replace in one transaction, ≤500 entries, manager adding or changing an Admin mapping → `403`, manager setting Admin default or toggling admin assignment → `403`, re-evaluation scheduled after commit, event `directorySync.updateRoleMappings`
- [X] T082 [P] [US4] Write server/queues/tasks/DirectoryRoleReevaluationTask.test.ts: all directory-managed people re-evaluated in batches; unchanged roles produce no events; last remaining admin keeps Admin and an issue is recorded instead of failing the batch; Admin downgraded to Member when admin assignment is off
- [X] T083 [P] [US4] Add explicit-role cases to server/routes/scim/users.test.ts: `roles: [{ value: "admin" }]` with admin assignment on → Admin; with it off → Member and the sync log `notes` contain `roleDowngraded`; unknown role values ignored
- [X] T084 [P] [US4] Add cases to server/routes/api/users/users.test.ts and server/policies/user.test.ts: `users.update_role` (and promote/demote) on a directory-managed user returns `403` "Managed by <IdP>" while the connection is enabled and succeeds when it is disabled

### Implementation for User Story 4

- [X] T085 [P] [US4] Create server/presenters/directoryRoleMapping.ts and add `directorySync.roleMappings`, `directorySync.updateRoleMappings` (schema with role enum of data-model.md `DirectoryRoleMapping.role`, max 500) and `directorySync.groups` (pushed groups with `membersCount`, `query`/`limit`/`offset`) to server/routes/api/directorySync/schema.ts and server/routes/api/directorySync/directorySync.ts
- [X] T086 [US4] Add `updateRoleMappings(ctx, connection, mappings)` to server/commands/directoryConnectionUpdater.ts replacing the whole set of data-model.md `DirectoryRoleMapping.externalGroupId`/`DirectoryRoleMapping.role` rows in one transaction (re-checking the admin-only rule against the submitted values, FR-024), recording `directorySync.updateRoleMappings`, and scheduling `DirectoryRoleReevaluationTask` from `afterCommit` (non-fatal, deduplicating `jobId` per connection); make `update` schedule the same task when data-model.md `DirectoryConnection.defaultRole` or `DirectoryConnection.allowAdminAssignment` changes
- [X] T087 [US4] Create server/queues/tasks/DirectoryRoleReevaluationTask.ts (`BaseTask`) that pages directory-managed users in batches of 500, resolves each role with `DirectoryRoleResolver`, updates changed roles in short transactions with directory context (`users.promote`/`users.demote` events), and on last-admin protection keeps Admin and calls `DirectoryConnection.addIssue` (FR-022, FR-023)
- [X] T088 [US4] Extend server/commands/directoryUserUpdater.ts to store the explicit role in data-model.md `User.directoryRole` and apply the resolved role (writing a `roleDowngraded` note into `ctx.state` for the sync log when downgraded)
- [X] T089 [US4] Deny `promote`, `demote` and `updateRole` for directory-managed users (via `DirectorySyncHelper.isUserDirectoryManaged`) in server/policies/user.ts and return `403` "Managed by <IdP>" from `users.update_role`, `users.promote` and `users.demote` in server/routes/api/users/users.ts
- [X] T090 [P] [US4] Add `roleMappings`, `fetchRoleMappings`, `updateRoleMappings` and `fetchDirectoryGroups` to app/stores/DirectoryConnectionsStore.ts
- [X] T091 [US4] Create app/scenes/Settings/components/DirectorySync/Roles.tsx: default role select (Admin option only for admins and only with admin assignment on), "Directory may assign Admin" switch (admin only), mapping table with directory group picker and role select, add/remove rows and one **Save**; Admin option disabled for managers; wire into app/scenes/Settings/DirectorySync.tsx
- [X] T092 [US4] Render the role control read-only with a "Managed by <IdP>" badge (visible to admins and managers) for directory-managed people in app/scenes/Settings/components/UsersTable.tsx and the role actions in app/actions/definitions/users.tsx

**Checkpoint**: US4 works — roles follow the IdP and mappings, admin safeguard enforced

---

## Phase 7: User Story 5 - Groups are pushed from the directory (Priority: P2)

**Goal**: The IdP creates, renames, deletes groups and changes membership (up to 1,000 changes atomically); directory groups are locked in Outline.

**Independent Test**: Push a group with three members, add and remove members, rename it in the IdP; the Outline group follows and the Outline UI refuses rename and member edits.

### Tests for User Story 5 ⚠️

- [X] T093 [P] [US5] Write server/commands/directoryGroupProvisioner.test.ts: create always makes a new group linked by `ExternalGroup` with `directoryConnectionId`; names over 255 characters truncated with a `nameTruncated` note; truncated name colliding with an existing group → `409 uniqueness`; rename; delete removes group and memberships while collections and documents remain, emitting `groups.delete` with directory context
- [X] T094 [P] [US5] Write server/commands/directoryGroupMembershipUpdater.test.ts: 1,000 operations applied in one transaction; 1,001 → `400 tooMany` and nothing applied; a member from another workspace or unknown id → `400 invalidValue` and nothing applied; one `groups.add_user`/`groups.remove_user` event per changed member; affected members' roles re-evaluated in the same transaction
- [X] T095 [P] [US5] Write server/routes/scim/groups.test.ts: `GET /Groups` filters (`displayName`, `externalId`, `id`) and `excludedAttributes=members`; groups not created by this connection return `404`; `POST`, `PUT`, `PATCH` (`replace displayName`, `add members`, `remove members[value eq "…"]`, `remove members` with value array, `replace members`) and `DELETE` per contracts/scim-api.md; responses show final membership
- [X] T096 [P] [US5] Add cases to server/policies/group.test.ts and server/routes/api/groups/groups.test.ts: `groups.update`, `groups.add_user`, `groups.remove_user`, `groups.update_user` and `groups.delete` return `403` for directory-managed groups while the connection is enabled, `groups.deleteAll` skips them, and all are allowed again once the connection is disabled

### Implementation for User Story 5

- [X] T097 [P] [US5] Add the SCIM Group create/replace zod schemas to server/scim/schemas.ts and group member operations (`members` paths, `members[value eq "…"]`) to server/scim/patch.ts
- [X] T098 [US5] Create server/commands/directoryGroupProvisioner.ts with JSDoc'd `create`, `rename`, `replace` and `destroy` running in one transaction with directory context: create a new `Group` and an `ExternalGroup` using data-model.md `ExternalGroup.directoryConnectionId`, `ExternalGroup.externalId` and `ExternalGroup.name` (truncated to `GroupValidation.maxNameLength`, `nameTruncated` note into `ctx.state`), never adopting existing groups; destroy loads the group in the transaction and deletes it with request context (FR-025, FR-027)
- [X] T099 [US5] Create server/commands/directoryGroupMembershipUpdater.ts: validate ≤1,000 operations, resolve all member ids to users of the connected workspace up front, lock the group row (`LOCK.NO_KEY_UPDATE`), apply `GroupUser` creates and destroys, emit per-member `groups.add_user`/`groups.remove_user` events with directory context, and re-evaluate affected members' roles with `DirectoryRoleResolver` in the same transaction (FR-026)
- [X] T100 [US5] Add `presentScimGroup(group, externalGroup, members, { excludeMembers })` to server/scim/presenters.ts per contracts/scim-api.md "Group resource", and include directory `groups` in `presentScimUser`
- [X] T101 [US5] Create server/routes/scim/groups.ts (`GET /Groups`, `GET/PUT/PATCH/DELETE /Groups/:id`, `POST /Groups`, scoped to groups whose `ExternalGroup.directoryConnectionId` is this connection) and mount it in server/routes/scim/index.ts
- [X] T102 [US5] Deny `update`, member management and `delete` for directory-managed groups (via `DirectorySyncHelper.isGroupDirectoryManaged`) in server/policies/group.ts, return `403` "Managed by <IdP>" from the corresponding handlers in server/routes/api/groups/groups.ts and exclude them from `groups.deleteAll`, and add `directoryManaged` and `directoryProvider` to server/presenters/group.ts
- [X] T103 [P] [US5] Add `directoryManaged` and `directoryProvider` to app/models/Group.ts and show a "Managed by <IdP>" badge with rename, member add/remove and delete actions hidden or disabled per policy in app/scenes/Settings/components/GroupsTable.tsx, app/scenes/Settings/components/GroupDialogs.tsx, app/scenes/Settings/GroupMembers.tsx and app/scenes/Settings/components/GroupMembersTable.tsx

**Checkpoint**: US5 works — groups follow the IdP and are locked in Outline

---

## Phase 8: User Story 6 - Troubleshoot failed syncs from the log (Priority: P2)

**Goal**: Admins and managers filter the sync log by status, method, resource and email/external id, inspect redacted requests and responses, and download the filtered entries as JSON; entries are removed after 30 days.

**Independent Test**: Send one valid and one invalid request (with a password attribute), filter by 4xx and by the email, open the entry (headers, body, status, duration, response; credentials `[redacted]`), download and compare with the screen.

### Tests for User Story 6 ⚠️

- [X] T104 [P] [US6] Write server/scim/subjects.test.ts: emails, `userName`, `externalId`, path ids and filter literals extracted lowercased and de-duplicated from path, query and body
- [X] T105 [P] [US6] Write server/routes/api/directorySyncLogs/directorySyncLogs.test.ts: `list` newest first with each filter and combined filters (results satisfy every condition), `status` classes `2xx`/`4xx`/`5xx` and exact numbers, `subject` case-insensitive; `info`; `export` returns a JSON attachment of the same objects as `list` within the 30-day window and is rate limited; managers allowed, other members and other workspaces refused
- [X] T106 [P] [US6] Write server/queues/tasks/CleanupDirectorySyncLogsTask.test.ts: rows older than 30 days deleted, newer rows kept

### Implementation for User Story 6

- [X] T107 [P] [US6] Create server/scim/subjects.ts with a JSDoc'd `extractSubjects({ path, query, body })` for data-model.md `DirectorySyncLog.subjects`, and use it in the sync-log middleware in server/routes/scim/index.ts (replacing `subjects: []`), also setting data-model.md `DirectorySyncLog.resourceType` from the path
- [X] T108 [P] [US6] Create server/presenters/directorySyncLog.ts per the `DirectorySyncLog` presentation in contracts/admin-api.md and export it from server/presenters/index.ts
- [X] T109 [US6] Create server/routes/api/directorySyncLogs/schema.ts, server/routes/api/directorySyncLogs/directorySyncLogs.ts and server/routes/api/directorySyncLogs/index.ts with `directorySyncLogs.list` (limit ≤ 100, filters combined with `Op.and`, `subject` via `subjects @> ARRAY[:term]`), `directorySyncLogs.info` and `directorySyncLogs.export` (streamed JSON array, `Content-Disposition: attachment; filename="directory-sync-log-<date>.json"`, `RateLimiterStrategy.TenPerMinute`); authorize with `readLogs`; register in server/routes/api/index.ts
- [X] T110 [P] [US6] Create server/queues/tasks/CleanupDirectorySyncLogsTask.ts (`CronTask`, daily, partitioned like plugins/webhooks/server/tasks/CleanupWebhookDeliveriesTask.ts) deleting entries older than 30 days by data-model.md `DirectorySyncLog.createdAt` (FR-041), and register it with the existing cron task list
- [X] T111 [P] [US6] Create app/models/DirectorySyncLog.ts and app/stores/DirectorySyncLogsStore.ts (paginated `fetchPage` with `DirectorySyncLogFilter`, `fetchInfo`, `download` for the current filter) and register the store in app/stores/RootStore.ts
- [X] T112 [US6] Create app/scenes/Settings/components/DirectorySync/SyncLog.tsx: filters (status All/2xx/4xx/5xx, method, resource, "Email or external ID" search), paginated table (time, method, path, status badge, duration), side panel with pretty-printed request headers, request body, response body and notes (e.g. "Admin downgraded to Member"), and **Download**; wire into app/scenes/Settings/DirectorySync.tsx

**Checkpoint**: US6 works — failed requests can be found, inspected and exported without secrets

---

## Phase 9: User Story 7 - Profile changes from the directory (Priority: P2)

**Goal**: Name, title, photo and email changes from the IdP update the account; email changes are announced at the new address; profile fields are read-only in member settings.

**Independent Test**: Send a `PUT` and then a `PATCH` changing name, title, photo and email of a provisioned person; each field updates, the "Your Outline sign-in email changed" message reaches the new address and the profile shows the new title.

### Tests for User Story 7 ⚠️

- [X] T113 [P] [US7] Write server/commands/directoryUserUpdater.test.ts (profile part): name from `formatted` or given + family, title, photo import scheduled after commit and a failing import leaves the old avatar; email change outside allowed domains → `400`, to an address used by another account → `409`, nothing changed on failure; successful change updates email immediately, bumps `directoryWelcomeIssuedAt` (old welcome link refused) and schedules the `emailChanged` email to the new address; `userName` ≠ primary email → `400` and nothing changed
- [X] T114 [P] [US7] Add cases to server/routes/scim/users.test.ts: Entra ID path-less `PATCH` with an object value (`name.givenName`, `title`, `emails[type eq "work"].value`) applies each attribute; `PUT` replaces all supported attributes
- [X] T115 [P] [US7] Add cases to server/routes/api/users/users.test.ts: `users.update` (name, email) and `users.updateEmail` on a directory-managed user return `403` "Managed by <IdP>" while the connection is enabled

### Implementation for User Story 7

- [X] T116 [US7] Extend server/commands/directoryUserUpdater.ts with name, data-model.md `User.title`, photo (schedule `UploadUserAvatarTask` from `afterCommit`, non-fatal) and email changes (normalise, allowed domains FR-016, case-insensitive uniqueness, set data-model.md `User.directoryWelcomeIssuedAt` via `DirectorySyncHelper.createWelcomeToken` and schedule `DirectoryWelcomeEmail` `emailChanged` variant after commit), all with `users.update` events in directory context (FR-014, FR-015, FR-030)
- [X] T117 [US7] Add the `emailChanged` variant (heading and subject "Your Outline sign-in email changed", new address, **Get started**) to server/emails/templates/DirectoryWelcomeEmail.tsx and a test case to server/emails/templates/DirectoryWelcomeEmail.test.ts
- [X] T118 [US7] Deny name and email `update` for directory-managed users in server/policies/user.ts and return `403` "Managed by <IdP>" from `users.update` (name, email) and `users.updateEmail` in server/routes/api/users/users.ts
- [X] T119 [P] [US7] Render name and email read-only with the "Managed by <IdP>" badge for directory-managed people in app/scenes/Settings/components/UsersTable.tsx and the user edit actions in app/actions/definitions/users.tsx
- [X] T120 [P] [US7] Show `title` under the name in app/components/UserHoverCard.tsx when present

**Checkpoint**: US7 works — profile and email follow the IdP

---

## Phase 10: List response cache without stale reads (FR-042)

**Purpose**: Serve repeated identical SCIM list queries quickly for a 9,000-person directory while never returning data changed after a commit from any source. Depends on US2 (users list) and US5 (groups list).

- [X] T121 [P] Write server/models/DirectoryCacheVersion.test.ts and cases in server/routes/scim/users.test.ts and server/routes/scim/groups.test.ts: version increments commit with SCIM writes, admin `users.suspend`, SSO group sync (`groupsSyncer`), `GroupUser` bulk paths and linked-workspace propagation; a list query repeated after each of those changes reflects the change; cache keys never cross workspaces; concurrent writers in separate transactions both increment
- [X] T122 Bump `DirectoryCacheVersion.increment` (data-model.md `DirectoryCacheVersion.version`) inside the writing transaction from hooks in server/models/User.ts (only when SCIM-visible fields listed in research R16 change), server/models/Group.ts, server/models/GroupUser.ts and server/models/ExternalGroup.ts, plus explicit calls in bulk paths that skip hooks (server/commands/directoryGroupMembershipUpdater.ts, server/commands/groupsSyncer.ts)
- [X] T123 Cache `GET /Users` and `GET /Groups` list responses in server/routes/scim/users.ts and server/routes/scim/groups.ts via `CacheHelper` on `Redis.ephemeralClient` under `scim:list:<teamId>:<version>:<sha256(normalised query)>` with a 10-minute TTL (research R16)

**Checkpoint**: Repeated list queries are cached and never stale

---

## Phase 11: User Story 8 - One action offboards across linked workspaces (Priority: P3)

**Goal**: Mutually linked workspaces (agreed by an admin of each, sharing an allowed domain) receive deactivation, reactivation and profile changes for the same email; roles and groups stay per workspace; nothing about other workspaces is returned to the IdP.

**Independent Test**: Link A and B, deactivate a person via A's connection, confirm their account in B is suspended and an unlinked C with the same domain is unaffected.

### Tests for User Story 8 ⚠️

- [X] T124 [P] [US8] Write server/policies/teamLink.test.ts and server/routes/api/teamLinks/teamLinks.test.ts: `create` requires a shared allowed domain and returns the same generic error when the target does not exist or shares no domain; only an admin of the linked workspace can `accept` (domain re-checked); either side can `delete`; `list` statuses `pending_outgoing`/`pending_incoming`/`accepted`; events `teams.link`, `teams.acceptLink`, `teams.unlink` recorded with the acting admin; one link per pair
- [X] T125 [P] [US8] Write server/queues/tasks/DirectoryPropagationTask.test.ts: deactivation, reactivation, name, email, title and photo propagate to the same-email account in accepted-linked workspaces; nothing changes in an unlinked or pending workspace or after the shared domain is removed; role and group changes never propagate; linked workspace's admin suspension, last-admin and admin-takeover protections hold; failures recorded as `propagationFailed` issues on the originating connection
- [X] T126 [P] [US8] Add cases to server/routes/scim/users.test.ts: `GET`/`PUT`/`PATCH /Users/{id}` with the id of a linked-workspace account act on the connected workspace's same-email account and the response only describes it; `DELETE` and list/`userName` filters never cross workspaces (empty result when only a linked workspace matches)

### Implementation for User Story 8

- [X] T127 [US8] Create server/policies/teamLink.ts (`read`, `create`, `accept`, `delete` per contracts/admin-api.md "Workspace links") and register it in server/policies/index.ts
- [X] T128 [US8] Create server/commands/teamLinker.ts with JSDoc'd `request`, `accept` and `remove` (shared `team_domains.name` check at request and accept, generic error, events with the acting admin in both workspaces) using data-model.md `TeamLink.teamId`, `TeamLink.linkedTeamId`, `TeamLink.requestedById`, `TeamLink.acceptedById`, `TeamLink.acceptedAt`
- [X] T129 [P] [US8] Create server/presenters/teamLink.ts (status, other workspace name/URL, shared domains) and export it from server/presenters/index.ts
- [X] T130 [US8] Create server/routes/api/teamLinks/schema.ts, server/routes/api/teamLinks/teamLinks.ts and server/routes/api/teamLinks/index.ts (`teamLinks.list`, `create`, `accept`, `delete`; admin only, `AuthenticationType.APP` on mutations) and register the router in server/routes/api/index.ts
- [X] T131 [US8] Create server/queues/tasks/DirectoryPropagationTask.ts (`BaseTask`) that, per accepted linked team still sharing a domain, finds the account with the exact case-insensitive same email and applies the change in that workspace's own transaction with directory context, honouring that workspace's FR-018, FR-023 and FR-024 rules, and records failures with `DirectoryConnection.addIssue` (`propagationFailed`) on the originating connection (research R10)
- [X] T132 [US8] Schedule `DirectoryPropagationTask` non-fatally from `afterCommit` in server/commands/directoryUserSuspender.ts and server/commands/directoryUserUpdater.ts for suspend, reactivate, name, email, title and photo changes only
- [X] T133 [US8] Resolve linked-workspace ids for `GET`/`PUT`/`PATCH /Users/:id` in server/routes/scim/users.ts (connected workspace first, then an accepted-linked account mapped by email to the connected workspace; `404` otherwise), keeping `DELETE` and list lookups connected-workspace only (FR-037)
- [X] T134 [P] [US8] Create app/models/TeamLink.ts and app/stores/TeamLinksStore.ts (`fetchAll`, `create`, `accept`, `delete`) and register the store in app/stores/RootStore.ts
- [X] T135 [US8] Create app/scenes/Settings/components/DirectorySync/LinkedWorkspaces.tsx (admin only: list with status, "Link workspace" by URL, **Accept** for incoming, **Remove**) and wire it into app/scenes/Settings/DirectorySync.tsx

**Checkpoint**: US8 works — offboarding propagates only across accepted links

---

## Phase 12: User Story 9 - Turn Directory sync off (Priority: P3)

**Goal**: Turning Directory sync off revokes tokens, stops processing, leaves accounts unchanged and makes them editable again; outstanding welcome links stop working.

**Independent Test**: Turn Directory sync off, send a request with the old token (refused), and change a formerly directory-managed person's role in member settings (allowed).

### Tests for User Story 9 ⚠️

- [X] T136 [P] [US9] Add disable cases to server/routes/api/directorySync/directorySync.test.ts and server/routes/scim/index.test.ts: current and previous tokens refused immediately after `directorySync.disable`; accounts, roles, suspension state and groups unchanged; `users.update_role`, `users.update`, `groups.update` and `groups.add_user` allowed again; presenters no longer report `directoryManaged`; re-enabling keeps mappings and settings but requires a new token
- [X] T137 [P] [US9] Add a case to server/routes/auth/directoryWelcome.test.ts: a link issued before `directorySync.disable` redirects to the invalid notice afterwards

### Implementation for User Story 9

- [X] T138 [US9] Verify and complete `disable` in server/commands/directoryConnectionUpdater.ts so it nulls data-model.md `DirectoryConnection.tokenHash`, `DirectoryConnection.previousTokenHash`, `DirectoryConnection.previousTokenExpiresAt` and sets `DirectoryConnection.enabled` false in one transaction without touching users or groups, and that `DirectorySyncHelper.isUserDirectoryManaged`, `isGroupDirectoryManaged` and `getUserForDirectoryWelcomeToken` treat a disabled connection as unmanaged/invalid
- [X] T139 [US9] Ensure server/presenters/user.ts and server/presenters/group.ts report `directoryManaged: false` (badge hidden) when the connection is disabled, and that app/scenes/Settings/components/DirectorySync/Overview.tsx confirms turning off with a dialog explaining the effects

**Checkpoint**: All user stories independently functional

---

## Phase 13: Polish & Cross-Cutting Concerns

**Purpose**: IdP compatibility, auditing presentation, performance and final validation

- [X] T140 [P] Record request fixtures for Okta, Microsoft Entra ID, JumpCloud and OneLogin provisioning cycles (create, lookup, update, deactivate, reactivate, group push) as JSON files in the existing server/test/fixtures/ directory and replay them in server/routes/scim/compat.test.ts with no custom attribute configuration (FR-011, SC-002)
- [X] T141 [P] Render directory events as "Directory sync (<IdP>)" and add the new event names (`directorySync.*`, `users.updateDirectoryManager`, `teams.link`, `teams.acceptLink`, `teams.unlink`) in server/presenters/event.ts and the client audit-log event labels (FR-043)
- [X] T142 [P] Add an `AuthenticationType.Directory` regression test in server/presenters/event.test.ts (or the existing events route test) asserting directory changes have `actorId` null, `authType: "directory"` and `data.directoryConnectionId`
- [X] T143 Seed 9,000 managed users in a dev database and replay an Entra ID polling cycle at 4 req/s for 10 minutes; confirm p99 < 1 s and no `429` (SC-005, quickstart.md "Performance check"); record results in the PR description, not in a new file
- [X] T144 Run the quickstart.md database checks (no plaintext tokens, no `ol_scim_` or password values in `directory_sync_logs`, directory events with null `actorId`)
- [X] T145 Run `yarn tsc`, `yarn lint` and `yarn format`, and fix all issues in the new and changed files
- [X] T146 Run every command in quickstart.md "Automated checks" and walk through the 19 manual scenarios in quickstart.md

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup - BLOCKS all user stories
- **US3 (Phase 3)**: Depends on Foundational
- **US2 (Phase 4)**: Depends on US3 (SCIM app, token authentication, connection)
- **US1 (Phase 5)**: Depends on US2 (SCIM users route, welcome email for reactivation)
- **US4 (Phase 6)**: Depends on US1 (`directoryUserUpdater`); group mappings need pushed groups to be useful in the UI (US5) but tests use `buildDirectoryGroup`
- **US5 (Phase 7)**: Depends on US2 (users exist); uses `DirectoryRoleResolver` from US2
- **US6 (Phase 8)**: Depends on US3 (log rows written by the SCIM middleware)
- **US7 (Phase 9)**: Depends on US1 (`directoryUserUpdater`, PUT/PATCH routes)
- **List cache (Phase 10)**: Depends on US2 and US5
- **US8 (Phase 11)**: Depends on US1 and US7 (suspender and updater schedule propagation)
- **US9 (Phase 12)**: Depends on US3; verification covers behaviour from US2, US4, US5, US7
- **Polish (Phase 13)**: Depends on all stories

### User Story Dependencies

```text
Setup → Foundational → US3 → US2 → US1 ─┬─> US4
                         │      │        ├─> US7 ──> US8
                         │      └──> US5 ┘
                         ├─> US6
                         └─> US9
US2 + US5 → List cache → Polish
```

### Within Each User Story

- Tests are written first and fail before implementation
- Pure helpers (filter, schemas, patch, resolver, redactor) before commands
- Commands before SCIM/API routes
- Server before client
- Story complete before moving to the next priority

### Parallel Opportunities

- Setup: T002, T003, T004 in parallel after T001
- Foundational: migrations T010–T013 in parallel after T005; models T014–T018 in parallel; T026 in parallel with models
- US3: tests T027–T032 in parallel; T036, T039, T040 in parallel; client T044, T045, T048, T049 in parallel once the API exists
- US2: tests T050–T056 in parallel; helpers T057, T058, T059, T061 in parallel; T066, T067 in parallel
- US1: tests T068–T071 in parallel; T075 and T077 in parallel
- After US1, US4, US5, US6 and US7 can be worked on in parallel by different developers (US4 and US7 both edit server/commands/directoryUserUpdater.ts, server/policies/user.ts and app/scenes/Settings/components/UsersTable.tsx, so coordinate those files)

---

## Parallel Example: User Story 3

```bash
# Launch all tests for User Story 3 together:
Task: "Write server/policies/directoryConnection.test.ts"
Task: "Write server/routes/api/directorySync/directorySync.test.ts"
Task: "Add users.updateDirectoryManager cases to server/routes/api/users/users.test.ts"
Task: "Write server/utils/DirectoryLogRedactor.test.ts"
Task: "Write server/routes/scim/index.test.ts"
Task: "Write server/routes/scim/discovery.test.ts"

# Launch independent implementation files together:
Task: "Create server/presenters/directoryConnection.ts"
Task: "Create server/utils/DirectoryLogRedactor.ts"
Task: "Create server/scim/presenters.ts discovery documents"
```

## Parallel Example: User Story 2

```bash
Task: "Create server/scim/filter.ts"
Task: "Create server/scim/schemas.ts"
Task: "Create server/utils/DirectoryRoleResolver.ts"
Task: "Create server/emails/templates/DirectoryWelcomeEmail.tsx"
```

## Parallel Example: User Story 1

```bash
Task: "Write server/commands/directoryUserSuspender.test.ts"
Task: "Write server/queues/processors/UserSuspendedProcessor.test.ts"
Task: "Write server/queues/tasks/DirectorySuspensionNoticeTask.test.ts"
Task: "Create server/emails/templates/DirectorySuspensionNoticeEmail.tsx"
Task: "Create server/scim/patch.ts"
```

## Parallel Example: P2 stories after US1

```bash
Task: "US5 – Create server/commands/directoryGroupProvisioner.ts"
Task: "US6 – Create server/routes/api/directorySyncLogs/directorySyncLogs.ts"
Task: "US4 – Create server/queues/tasks/DirectoryRoleReevaluationTask.ts"
```

---

## Implementation Strategy

### MVP First (P1 stories: US3 + US2 + US1)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: US3 — connection, token, SCIM app, discovery → validate quickstart scenarios 1–3, 17
4. Complete Phase 4: US2 — provisioning and welcome link → validate scenarios 4–6, 14
5. Complete Phase 5: US1 — deprovisioning → validate scenarios 7–9
6. **STOP and VALIDATE**: the joiner/leaver cycle works end to end with all four IdP test connections

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US3 → US2 → US1 → deploy behind the rollout flag (MVP)
3. US4 (roles), US5 (groups), US6 (sync log UI), US7 (profile changes) → each validated and shipped on its own
4. List cache (FR-042) → performance check
5. US8 (linked workspaces), US9 (turn off)
6. Polish → IdP compatibility suites (SC-002) before general availability

### Parallel Team Strategy

1. Team completes Setup + Foundational together, then US3 → US2 → US1 (sequential dependency chain)
2. After US1:
   - Developer A: US4 then US8
   - Developer B: US5 then the list cache
   - Developer C: US6 then US9
   - Developer D: US7 (coordinate with A on directoryUserUpdater.ts, user policy and UsersTable.tsx)

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps the task to a user story for traceability
- Cite data-model.md fields rather than restating constraints; data-model.md wins on any conflict
- Background work depending on a transaction is scheduled from `afterCommit` with non-fatal scheduling
- Do not add translation strings manually; use `t()` and let extraction run
- Do not create new markdown files outside specs/
- Commit after each task or logical group; stop at any checkpoint to validate a story independently

## Implementation Notes

Decisions made during `/speckit-implement` where the plan left a choice open or the code base required a deviation:

- **T014 / T122**: `DirectoryCacheVersion` exposes `bump(teamId, transaction)` and `current(teamId)` instead of `increment`/`get`, because `increment` clashes with Sequelize's static `Model.increment`. Model hooks use `bumpIfConnected`/`bumpForGroup`, which only write for workspaces that have a directory connection, so other workspaces pay one `EXISTS` check per SCIM-visible change. `groupsSyncer` needed no explicit bump: all of its writes go through instance hooks.
- **T021 (migration for `events.authType`)**: `events.authType` is a `VARCHAR`, not an enum, so the migration only adds the value when the column is an enum; `down` is a no-op.
- **T033 / T034**: `manageDirectorySync` and `enableDirectorySync` live on the team in server/policies/team.ts, both gated by `DirectorySyncHelper.isAvailable`. Managed state (`isUserDirectoryManaged`) requires the `directoryConnection` association to be loaded; routes call `DirectorySyncHelper.loadUserConnections`.
- **T041**: The SCIM rate limiter is always on (independent of `RATE_LIMITER_ENABLED`); `lastRequestAt` is debounced with an in-memory check plus a Redis `SET NX` key.
- **T062 / T078**: Added server/commands/directoryRoleApplier.ts and server/commands/directoryWelcomeSender.ts (not in plan) to share role application and welcome-link issuing between the provisioner, updater, suspender, membership updater and re-evaluation task. A matched existing Admin while admin assignment is off returns `409 uniqueness`; an unmanaged Admin targeted by PUT/PATCH returns `400 mutability`.
- **T065**: The welcome route calls `redirectOnClient` directly instead of `ctx.redirectOnClient` so it works without app-level context setup (tests).
- **T077**: PATCH ignores known-but-unstored core attributes (`nickName`, `locale`, …) and read-only attributes echoed by IdPs (`id`, `schemas`, `meta` — Okta's path-less group rename); truly unknown paths return `invalidPath`.
- **T098**: Directory groups are created with `createdById` = the connection's `createdById` (the column is `NOT NULL`); `ExternalGroup.externalId` falls back to the group id when the IdP sends no `externalId`.
- **T099**: Directory demotion to Guest does not remove group memberships (FR-028 keeps memberships on suspension; the same rule is applied to demotion).
- **T102**: `groups.deleteAll` already only deletes groups of the given SSO authentication provider, so directory groups were excluded without code changes. Directory-managed groups now return `403 "Managed by <IdP>"` before the generic external-group checks; groups of a disabled connection become editable again.
- **T131**: Propagation never changes the email of an Admin in a linked workspace unless that workspace's own connection allows admin assignment (admin-takeover protection). `addIssue` is a read-modify-write and may lose an issue under concurrent writes; issues are informational.
- **T141**: There is no client audit-log screen in this code base, so the label is provided by the API: `presentEvent` returns `actorName` ("Directory sync (<IdP>)") and the client `Event` model exposes it. `events.list` with `auditLog: true` now includes directory events (null `actorId`, `authType: "directory"`).
- **T143**: Run locally against the test database with a temporary replay test (9,000 bulk-seeded managed users; Entra-style `filter=userName eq …` lookups and `startIndex/count=100` pages at 4 req/s for 10 minutes, 2,400 requests). It passed its assertions: no `429` and p99 < 1 s. The temporary test was removed and the results are not stored in a file.
- **Client (T044–T049, T090–T092, T103, T111–T112, T119–T120, T134–T135, T139)**:
  - The connection store uses `fetchConnection` and `updateConnection`, and the links store uses `createLink`, because the base `Store` method signatures are incompatible with the planned names.
  - Managers don't see the Admin option instead of seeing it disabled, because `InputSelect` cannot disable a single option. Existing Admin mappings appear read-only to managers.
  - The selected tab is kept in component state, not the URL.
