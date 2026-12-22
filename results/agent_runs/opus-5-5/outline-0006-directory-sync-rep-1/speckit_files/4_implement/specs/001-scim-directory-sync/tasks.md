---

description: "Task list for Directory Sync (SCIM 2.0 Provisioning)"
---

# Tasks: Directory Sync (SCIM 2.0 Provisioning)

**Input**: Design documents from `/specs/001-scim-directory-sync/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (`scim-api.md`, `internal-api.md`, `ui.md`), quickstart.md

**Tests**: Included. The spec does not ask for TDD explicitly, but SC-007 and SC-008 require verification "by automated tests", quickstart.md §1 makes the collocated Vitest specs the primary validation, and AGENTS.md requires collocated unit tests for business logic. Test tasks therefore cover the spec files listed in quickstart.md §1 (decision recorded here because no one was available to confirm). Server specs that use `vi.mock` or `vi.resetModules` MUST start with `// @vitest-isolate true`. Do not create new test directories.

**Organization**: Tasks are grouped by user story so that each story can be implemented and tested independently.

**Field constraints**: `data-model.md` is the canonical source for every field constraint. Tasks cite fields as `data-model.md Entity.field` instead of restating them; a task states a constraint only where it adds a task-specific narrowing.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US6)
- Every task names exact file paths

## Path Conventions

Web service + web application in the existing monorepo: `server/`, `app/`, `shared/` at the repository root (see plan.md "Project Structure"). Migrations go in `server/migrations/` and are generated with `yarn sequelize migration:create --name=<name>`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Shared types, flags and configuration that everything else imports

- [X] T001 Add `DIRECTORY_SYNC_ENABLED` (boolean, default `true`, JSDoc explaining it hides Directory Sync entirely when `false`) to `server/env.ts` and document it in `.env.sample` (research R10)
- [X] T002 [P] Add `PlanFeature.DirectorySync = "directorySync"` to `shared/types/plans.ts` so Business and Enterprise get it and Community/Standard/Legacy do not (research R10)
- [X] T003 [P] Add `DirectoryIdp` enum (values per `data-model.md DirectoryConnection.idp`) and `SuspensionSource` enum (values per `data-model.md User.suspensionSource`) to `shared/types/user.ts` and re-export them from `shared/types/index.ts` if that file re-exports user types
- [X] T004 [P] Add `DirectorySyncValidation` (max role-mapping entries per `data-model.md DirectoryConnection.roleMapping`, max title length per `data-model.md User.title`) to `shared/validations.ts`
- [X] T005 [P] Add the new event names from `data-model.md` §7 (`directory_connections.create|update|enable|disable|token_generated|tokens_revoked`, `users.update_directory_manager`) to the `Event` type union in `server/types.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, policies, entitlement, role helper and the SCIM router skeleton (auth, rate limit, error format, request logging with redaction, discovery). Plan "Implementation phases" step 1.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Migrations

- [X] T006 Create migration `server/migrations/<ts>-create-directory-connections.js` for table `directory_connections` with every column, default, FK and index from `data-model.md` §1: `DirectoryConnection.id`, `DirectoryConnection.teamId` (unique), `DirectoryConnection.enabled`, `DirectoryConnection.idp`, `DirectoryConnection.tokenHash` and `DirectoryConnection.previousTokenHash` (partial unique indexes where not null), `DirectoryConnection.tokenLast4`, `DirectoryConnection.tokenCreatedAt`, `DirectoryConnection.previousTokenExpiresAt`, `DirectoryConnection.defaultRole`, `DirectoryConnection.roleMapping`, `DirectoryConnection.manageAdmins`, `DirectoryConnection.lastRequestAt`, `DirectoryConnection.createdById`, timestamps; include a working `down`
- [X] T007 Create migration `server/migrations/<ts>-add-directory-columns-to-users.js` adding `data-model.md User.externalId` (with partial unique index `(teamId, externalId)`), `User.directoryConnectionId` (FK SET NULL, indexed), `User.directoryRole`, `User.title`, `User.suspensionSource`, `User.canManageDirectory` (depends on T006)
- [X] T008 [P] Create non-transactional migration `server/migrations/<ts>-add-users-team-id-lower-email-index.js` that runs `CREATE INDEX CONCURRENTLY users_team_id_lower_email ON users ("teamId", lower(email))` (and `DROP INDEX CONCURRENTLY` on down), following existing concurrent-index migrations in `server/migrations/` (data-model.md §2 "New index")
- [X] T009 Create migration `server/migrations/<ts>-add-directory-columns-to-groups-and-external-groups.js`: make `data-model.md ExternalGroup.authenticationProviderId` nullable, add `ExternalGroup.directoryConnectionId` (FK CASCADE), `ExternalGroup.displayName`, the `num_nonnulls` CHECK constraint and both indexes from data-model.md §3, and add `data-model.md Group.directoryConnectionId` (FK SET NULL, indexed) (depends on T006)
- [X] T010 Create migration `server/migrations/<ts>-create-directory-sync-logs.js` for table `directory_sync_logs` with `data-model.md DirectorySyncLog.id`, `DirectorySyncLog.teamId`, `DirectorySyncLog.directoryConnectionId`, `DirectorySyncLog.method`, `DirectorySyncLog.path`, `DirectorySyncLog.query`, `DirectorySyncLog.resource`, `DirectorySyncLog.status`, `DirectorySyncLog.durationMs`, `DirectorySyncLog.requestHeaders`, `DirectorySyncLog.requestBody`, `DirectorySyncLog.requestBodyRaw`, `DirectorySyncLog.responseBody`, `DirectorySyncLog.subjects` (GIN index), `DirectorySyncLog.createdAt` (indexes `(directoryConnectionId, createdAt DESC)` and `(createdAt)`), no `updatedAt` (depends on T006)

### Models

- [X] T011 Create `server/models/DirectoryConnection.ts` (named export, extends `IdModel`, JSDoc on all public members) mapping every field in `data-model.md` §1 with Sequelize validators for `data-model.md DirectoryConnection.idp`, `DirectoryConnection.defaultRole` and `DirectoryConnection.roleMapping` (validation rules list in §1), associations from §1, and methods: `static findByToken(token)` (hash with `hash()` from `server/utils/crypto.ts`; lookup per research R2 incl. `DirectoryConnection.previousTokenExpiresAt`), `generateToken()` returning the plaintext `ol_scim_` + 40 chars and rotating `DirectoryConnection.tokenHash` → `DirectoryConnection.previousTokenHash` with a 1 h expiry, `revokeTokens()` nulling `tokenHash`, `tokenLast4`, `tokenCreatedAt`, `previousTokenHash`, `previousTokenExpiresAt`, `get baseUrl` (`${env.URL}/scim/v2`), and `idpLabel` for the "Managed by <IdP>" text; replace `roleMapping` as a whole on update, never mutate in place
- [X] T012 [P] Create `server/models/DirectorySyncLog.ts` (named export, `IdModel`, `updatedAt: false`, immutable rows) mapping every field in `data-model.md` §5 (`DirectorySyncLog.method`, `DirectorySyncLog.path`, `DirectorySyncLog.resource`, `DirectorySyncLog.status`, `DirectorySyncLog.subjects`, etc.) with `belongsTo` Team and DirectoryConnection
- [X] T013 [P] Extend `server/models/User.ts` with `data-model.md User.externalId`, `User.directoryConnectionId` (+ `belongsTo DirectoryConnection`), `User.directoryRole`, `User.title`, `User.suspensionSource`, `User.canManageDirectory`, and derived getters `isDirectoryManaged` and `isSuspendedByDirectory` (data-model.md §2 "Derived getters"; null `suspensionSource` with non-null `suspendedAt` counts as `user`)
- [X] T014 [P] Extend `server/models/ExternalGroup.ts` (`data-model.md ExternalGroup.authenticationProviderId` now optional, `ExternalGroup.directoryConnectionId`, `ExternalGroup.displayName`, `belongsTo DirectoryConnection`) and `server/models/Group.ts` (`data-model.md Group.directoryConnectionId`, getter `isDirectoryManaged`)
- [X] T015 Register `DirectoryConnection` and `DirectorySyncLog` in `server/models/index.ts` (depends on T011, T012)
- [X] T016 [P] Add `buildDirectoryConnection({ teamId?, enabled?, manageAdmins?, ... })` (returns connection plus a generated plaintext token) and options for directory-managed users (`directoryConnectionId`, `externalId`) to `server/test/factories.ts`
- [X] T017 Write `server/models/DirectoryConnection.test.ts`: token prefix and hashing (no plaintext stored), `findByToken` for current, previous-within-1h, previous-after-1h (fake timers), revoked, and disabled connection; `roleMapping` validation per `data-model.md DirectoryConnection.roleMapping`

### Entitlement, policies and role helper

- [X] T018 [P] Create `server/utils/directorySync.ts` with exported, JSDoc'd `isDirectorySyncAvailable(team)` (research R10) and `DirectoryRoleHelper` with `resolve({ connection, team, explicitRole, groupExternalIds })` (order per FR-020 and research R12, Admin > Member > Viewer > Guest, using `data-model.md DirectoryConnection.roleMapping` and `DirectoryConnection.defaultRole`, guest → viewer without `PlanFeature.Guests` and on a team domain per research R20) and `assertAdminProtection({ connection, user, nextRole, action })` throwing `ScimError(403)` with an explanatory detail when `data-model.md DirectoryConnection.manageAdmins` is off (research R12)
- [X] T019 [P] Write `server/utils/directorySync.test.ts`: role resolution order, highest-mapped-role selection, guest fallback, admin-protection refusals, entitlement with stubbed `env.isCloudHosted`, team plan and `DIRECTORY_SYNC_ENABLED`
- [X] T020 [P] Create `server/policies/directoryConnection.ts` with `manageDirectory` and `administerDirectory` abilities on `Team` (research R11; `manageDirectory` uses `data-model.md User.canManageDirectory` and, for non-admins, `DirectoryConnection.enabled`) and import it from `server/policies/index.ts`
- [X] T021 [P] Extend `server/presenters/user.ts` to add `data-model.md User.title` for everyone, `directoryManaged`/`directoryIdp` only when the viewer is an admin or directory manager, `User.canManageDirectory` for admins and the user themself, and `suspensionSource` alongside `suspendedAt` (data-model.md §2 "Presenter")
- [X] T022 [P] Add `title`, `directoryManaged`, `directoryIdp`, `canManageDirectory` and `suspensionSource` observable fields to `app/models/User.ts`, and `directoryConnectionId`/`isDirectoryManaged` to `app/models/Group.ts`

### SCIM utilities

- [X] T023 [P] Create `server/utils/scim/errors.ts`: `ScimError` class (status, `scimType`, safe `detail`), schema constants, and `toScimError(err)` mapping `ValidationError` (incl. "At least one admin is required" → 400 `mutability`), `PaymentRequiredError`/seat errors → 403, Sequelize unique errors → 409 `uniqueness`, not-found → 404, else generic 500 (contracts/scim-api.md "Error format")
- [X] T024 [P] Create `server/utils/scim/redact.ts` (`redactHeaders`, `redactBody`, `redactRawText`, `extractSubjects`) per research R9: normalized key matching (case, `_` and `-` insensitive), PatchOp `path: "password"` values and path-less `value.password`, regex pass over unparseable text, `[REDACTED]` marker; `extractSubjects` produces lowercased values for `data-model.md DirectorySyncLog.subjects`
- [X] T025 [P] Write `server/utils/scim/redact.test.ts`: `Authorization`, `Cookie`, `X-Api-Key`-style headers, nested `password`, `clientSecret`, `refresh_token`, PatchOp password path, path-less value objects, raw unparseable text, and that non-secret values are unchanged (FR-037, SC-007)
- [X] T026 [P] Create `server/utils/scim/filter.ts`: hand-written parser for only the FR-002 filters (research R6), returning a typed AST and a `toWhere()` helper that composes with existing conditions via `Op.and`; anything else throws `ScimError(400, "invalidFilter")`
- [X] T027 [P] Write `server/utils/scim/filter.test.ts`: each supported filter, case-insensitive attribute and operator, JSON escapes in values, `emails[type eq "work"].value eq`, and rejection of `sw`, `pr`, `and`/`or`, unknown attributes
- [X] T028 [P] Create `server/utils/scim/patch.ts`: normalize PatchOp operations (case-insensitive `op`, path-less `value` objects expanded to attribute paths, supported path lists for users and groups per research R7, unsupported path → `ScimError(400, "invalidPath")`, bad op → `invalidSyntax`)
- [X] T029 [P] Write `server/utils/scim/patch.test.ts`: Entra path-less replace with `{ active: "False" }`, `Add`/`Replace`/`Remove` casing, `members[value eq "id"]` remove, unsupported path
- [X] T030 Create `server/routes/scim/schema.ts`: Zod 4 schemas for User and Group create/replace and PatchOp with the normalization from research R7 (string booleans for `active`, `emails` primary selection, `password` dropped, unknown attributes ignored, extension `role` values per `data-model.md User.directoryRole`), returning typed inputs; enforce `userName` = primary email per `data-model.md` §2 validation rules (→ 400 `invalidValue`) (depends on T023, T028)

### SCIM router skeleton

- [X] T031 [P] Create `server/routes/scim/middlewares/scimErrorHandler.ts`: catches all errors, applies `toScimError`, writes the SCIM error body with `application/scim+json; charset=utf-8`, never exposing internals (FR-004)
- [X] T032 [P] Create `server/routes/scim/middlewares/scimAuthentication.ts`: bearer parsing, `DirectoryConnection.findByToken`, load team, 401 for missing/unknown/expired/revoked tokens, 403 when `data-model.md DirectoryConnection.enabled` is false, team suspended/deleted, or `isDirectorySyncAvailable` false; set typed `ctx.state.scim = { connection, team, tokenSlot }` (research R3)
- [X] T033 [P] Create `server/routes/scim/middlewares/scimRateLimiter.ts`: `RateLimiterRedis` on `Redis.ephemeralClient`, 50 points per 1 s keyed `scim:{connectionId}:{tokenSlot}`, SCIM 429 with `Retry-After`, insurance fallback on Redis failure (research R4)
- [X] T034 Create `server/routes/scim/middlewares/scimRequestLogger.ts` and `DirectorySyncLogHelper.record()` in `server/utils/scim/log.ts`: buffer raw body (1 MB limit → 413), on response `finish` write a `DirectorySyncLog` row without awaiting (errors logged, never thrown) using T024 redaction for `data-model.md DirectorySyncLog.requestHeaders`, `DirectorySyncLog.requestBody`, `DirectorySyncLog.requestBodyRaw`, `DirectorySyncLog.responseBody`, `DirectorySyncLog.subjects`, derive `DirectorySyncLog.resource`; write only when a connection resolved; debounce `data-model.md DirectoryConnection.lastRequestAt` to once per 10 s per connection in Redis; emit one structured `Logger.info("http", "scim request", …)` line and `Metrics` `scim.requests`/`scim.latency` per request (FR-036, FR-041) (depends on T024, T012)
- [X] T035 [P] Create `server/presenters/scim/listResponse.ts` (ListResponse with `totalResults`, 1-based `startIndex`, `itemsPerPage`, `attributes`/`excludedAttributes` handling for top-level attributes) and `server/presenters/scim/discovery.ts` (ServiceProviderConfig, ResourceTypes incl. Outline extension, Schemas of supported attributes only) per contracts/scim-api.md "Discovery"
- [X] T036 Create `server/routes/scim/discovery.ts` with `GET /ServiceProviderConfig`, `GET /ResourceTypes`, `GET /ResourceTypes/:id`, `GET /Schemas`, `GET /Schemas/:urn` (depends on T035)
- [X] T037 Create `server/routes/scim/index.ts`: Koa app + `koa-router` with order request logger → error handler → authentication → rate limiter → body parser (`application/scim+json` and `application/json`, 1 MB) → routes; return 404 for everything when `env.DIRECTORY_SYNC_ENABLED` is false; register `discovery.ts` (depends on T031–T034, T036)
- [X] T038 Mount the router with `app.use(mount("/scim/v2", scim))` next to the `/api` and `/mcp` mounts in `server/services/web.ts`, before `attachCSRFToken()` and `csp()` (research R1) (depends on T037)
- [X] T039 Write `server/routes/scim/auth.test.ts`: 401 for missing/unknown/revoked/expired-previous token with no workspace data in the body, 403 for disabled connection, suspended team, not-entitled cloud team; previous token works within 1 h (fake timers); 51 requests in a second → at least one 429 with `Retry-After` and no writes; `DIRECTORY_SYNC_ENABLED=false` → 404; discovery responses and SCIM content type

**Checkpoint**: Foundation ready. `curl -H "Authorization: Bearer <token>" /scim/v2/ServiceProviderConfig` returns 200 and a log row is written. User story work can begin.

---

## Phase 3: User Story 1 - Leaver loses all access in one step (Priority: P1) 🎯 MVP

**Goal**: `active: false` (PATCH, PUT) or `DELETE /Users/{id}` suspends the account in the connected workspace, ends sessions, collaboration, API keys and OAuth access, keeps content, and marks the account "Suspended by <IdP>"; `active: true` lifts only directory suspensions.

**Independent Test**: With a connection and a directory-managed active user (factory) who has a session JWT, an API key and an OAuth authentication, send PATCH `active:"False"`, PUT `active:false`, and DELETE; verify 200/200/204 with `active:false`, the next `/api/auth.info` with each credential is refused, documents are unchanged, and `active:true` restores directory but not admin suspensions.

### Tests for User Story 1

- [X] T040 [P] [US1] Write the US1 section of `server/routes/scim/users.test.ts`: acceptance scenarios US1-1 to US1-7 (string `"False"`, JumpCloud PUT, DELETE never deletes rows or documents, credentials rejected on next use, `users.suspend` event with null `actorId` and `data.source = "scim"`, admin-suspension stays with response `active:false`), admin-access-revoked email scheduled when keys/apps exist, GET/PATCH/DELETE on another workspace's user id → 404 with that user unchanged

### Implementation for User Story 1

- [X] T041 [P] [US1] Create `server/presenters/scim/user.ts` producing the User resource in contracts/scim-api.md (`active` from `suspendedAt`, `title` from `data-model.md User.title`, `externalId` from `User.externalId`, effective role in the extension, directory-linked `groups`, `meta.location`, never `password`)
- [X] T042 [US1] Create `server/commands/scimUserProvisioner.ts` with exported, JSDoc'd functions sharing a `ScimContext` (`connection`, `team`, `transaction`, request ip); implement `findUserInTeam(id)` (UUID check, `teamId` scoped, `LOCK.NO_KEY_UPDATE` with `lock.of` User), `linkIfUnmanaged(user, externalId?)` setting `data-model.md User.directoryConnectionId` and `User.externalId` under `assertAdminProtection`, and `setActive(user, active)`: deactivation sets `suspendedAt`, `suspendedById: null`, `data-model.md User.suspensionSource` = `directory`, rotates `jwtSecret`, uses `updateWithCtx` with `name: "suspend"` and `data: { source: "scim", directoryConnectionId }` on a context with no user (research R13, R18), refuses the last active admin via `User.checkRoleChange`-equivalent guard (→ 400 `mutability`), and records `Metrics.timing("scim.deactivation_to_suspension")`; activation lifts only `isSuspendedByDirectory` suspensions and schedules (afterCommit, `scheduleOptional`) the welcome email hook defined in US2 when available
- [X] T043 [US1] Collect the user's `ApiKey` names/last4 and `OAuthAuthentication` client names before suspending in `server/commands/scimUserProvisioner.ts` and schedule `DirectoryAccessRevokedNotificationTask` with `afterCommit` + `scheduleOptional` when any exist (FR-017)
- [X] T044 [P] [US1] Create `server/queues/tasks/DirectoryAccessRevokedNotificationTask.ts` (sends to all active workspace admins) and `server/emails/templates/DirectoryAccessRevokedEmail.tsx` with the copy in contracts/ui.md "Emails"
- [X] T045 [US1] Create `server/routes/scim/users.ts` with `GET /Users/:id`, `PUT /Users/:id`, `PATCH /Users/:id`, `DELETE /Users/:id` (each write in one `sequelize.transaction`, `active` handling through `setActive`, DELETE → 204), thin handlers delegating to `scimUserProvisioner`, and register it in `server/routes/scim/index.ts` (other PUT/PATCH attributes are added in US2/US3/US6)
- [X] T046 [US1] Update `users.suspend` to set `data-model.md User.suspensionSource` = `user` and `users.activate` to clear it in `server/routes/api/users/users.ts` (and the `User` model suspend/activate helpers in `server/models/User.ts` if they own the update) so admin suspensions are distinguishable (FR-015)
- [X] T047 [P] [US1] Show "Suspended by <IdP>" with the suspension time for rows where `suspensionSource === "directory"` in `app/scenes/Settings/components/UsersTable.tsx` (admins and directory managers only, using `directoryIdp`)

**Checkpoint**: Deprovisioning works end to end for directory-managed users. This is the MVP.

---

## Phase 4: User Story 2 - Joiner is ready on day one (Priority: P1)

**Goal**: `POST /Users` creates or links (case-insensitive email, same workspace) a directory-managed account with name, title, photo and resolved role; list/filter lookups are always current; a welcome email with a **Get started** link leads to the workspace sign-in with the email prefilled.

**Independent Test**: POST `/Users` with a new email (201, created, welcome email queued) and with an existing SSO account's email in different case (201, same id, no second row); both have `externalId` and `directoryConnectionId`; `GET /Users?filter=userName eq "…"` finds them immediately; the welcome link redirects to `/login?email=…` without a session.

### Tests for User Story 2

- [X] T048 [P] [US2] Write the US2 section of `server/routes/scim/users.test.ts`: scenarios US2-1 to US2-6 and US2-9 (create, case-insensitive link, `userName` ≠ email → 400 `invalidValue` with nothing changed, OneLogin typeless emails, Okta `password` accepted and absent from DB and `directory_sync_logs`, photo schedules `UploadUserAvatarTask`), duplicate `externalId` → 409, two concurrent POSTs for one email in separate transactions → one row, `active:false` on create → suspended and no email, filters/list/pagination, filter results reflecting an account created by `userProvisioner` moments earlier, same email in another workspace ignored, `id eq` with another workspace's id → empty ListResponse
- [X] T049 [P] [US2] Write `server/routes/auth/directoryWelcome.test.ts`: valid link → 302 to `/login?email=…` with no session `Set-Cookie`; expired (fake timers 7 d), after suspension (rotated secret), and other-workspace host → 302 to `/login?notice=welcome-expired`
- [X] T050 [P] [US2] Add a case to `server/commands/userProvisioner.test.ts` proving a SCIM-created user (no `UserAuthentication`, `lastActiveAt: null`) is linked, not duplicated, on first SSO sign-in (US2-8)

### Implementation for User Story 2

- [X] T051 [US2] Implement `createOrLink(input)` in `server/commands/scimUserProvisioner.ts`: `LockHelper.acquire(sequelize, "scim:user:{teamId}:{lower(email)}", transaction)` from `server/storage/LockHelper.ts`, match `lower(email)` within `teamId` (exact equality; uniqueness per `data-model.md User.email`), link existing accounts via `linkIfUnmanaged` or create a user shaped like an invite (no domain rule, research R20); map name per `data-model.md User.name` (§2 validation rules), `data-model.md User.title` (truncate per its rule), `User.externalId` (409 on conflict), `User.directoryRole`, role via `DirectoryRoleHelper.resolve` with `assertAdminProtection`; emit `users.create`/`users.update` with `source: "scim"`
- [X] T052 [US2] Implement `list({ filter, startIndex, count, attributes })` in `server/commands/scimUserProvisioner.ts` using `server/utils/scim/filter.ts` (`teamId` always applied with `Op.and`, ordered `createdAt, id`, count max 200, no cache per research R5)
- [X] T053 [US2] Add `GET /Users` and `POST /Users` (201 for created and linked) to `server/routes/scim/users.ts`, and extend PUT/PATCH so `userName`/email, `externalId` and extension role are accepted and writes to unmanaged accounts link them (omitted extension role on PUT clears `data-model.md User.directoryRole`)
- [X] T054 [US2] Schedule `UploadUserAvatarTask` (`server/queues/tasks/UploadUserAvatarTask.ts`) with `afterCommit` + `scheduleOptional` when `photos[type eq "photo"].value` is set or changed, accepting only absolute `https:` URLs, in `server/commands/scimUserProvisioner.ts` (research R16)
- [X] T055 [P] [US2] Add `getDirectoryWelcomeToken()` to `server/models/User.ts` producing the JWT described in `data-model.md` §6 (Welcome message) signed with `jwtSecret`, plus a verifier helper next to the existing token helpers
- [X] T056 [P] [US2] Create `server/emails/templates/DirectoryWelcomeEmail.tsx` (invitation category, workspace sender, heading "Welcome to <workspace>", **Get started** → `${team.url}/auth/directory.welcome?token=…`, "This link works for 7 days.") per contracts/ui.md "Emails"
- [X] T057 [US2] Schedule `DirectoryWelcomeEmail` with `afterCommit` + `scheduleOptional` on create (not when created inactive) and on reactivation in `server/commands/scimUserProvisioner.ts` (FR-027) (depends on T055, T056)
- [X] T058 [US2] Create `server/routes/auth/directoryWelcome.ts` implementing `GET /auth/directory.welcome` per contracts/internal-api.md "Auth route" (verify signature, type, expiry, `teamId` matches host team, user not suspended; redirect only, never a session) and register it in `server/routes/auth/index.ts`
- [X] T059 [P] [US2] Prefill the email field from `?email=` and show the `notice=welcome-expired` message from contracts/ui.md "Login" in `app/scenes/Login/Login.tsx` (and the relevant file in `app/scenes/Login/components/`)

**Checkpoint**: US1 + US2 form the minimum viable provisioning loop and pass IdP create/read/list/deactivate validation.

---

## Phase 5: User Story 3 - IdP groups become Outline groups and drive roles (Priority: P2)

**Goal**: SCIM groups become linked Outline groups with atomic membership changes; roles resolve from explicit role, mapped groups or default; admin protection and last-admin rules hold; directory groups and roles are read-only in Outline.

**Independent Test**: POST a group with members, set a mapping to Viewer via `DirectoryConnection` model update in the test, and verify the Outline group and memberships exist, members' roles become Viewer after the reconcile task, `groups.update`/`groups.add_user` and `users.update_role` are refused, and a 1,000-member PATCH with one unknown id adds nobody.

### Tests for User Story 3

- [X] T060 [P] [US3] Write `server/routes/scim/groups.test.ts`: scenarios US3-1, US3-2 (1,000 members in one path-less Entra PATCH; same with one unknown id → 400 `invalidValue`, no memberships), US3-3, US3-7, US3-8, US3-9 (300-character name → 255-character `groups.name`, `displayName eq` on full name), PUT member replacement, DELETE → 204 with `groups.delete` event, duplicate `externalId` → 409, other workspace's group/member ids → 404/400
- [X] T061 [P] [US3] Write `server/queues/tasks/DirectoryRoleReconcileTask.test.ts`: mapping and default-role changes update all managed users, admins skipped when `manageAdmins` is off, explicit `directoryRole` wins, and a seeded 9,000-user run completes under 60 seconds
- [X] T062 [P] [US3] Add cases to `server/policies/group.test.ts` and `server/routes/api/users/users.test.ts`: directory groups refuse rename, member edits and delete while the connection is enabled (collection access still allowed), and `users.update_role` refuses directory-managed users while enabled and allows them once disabled

### Implementation for User Story 3

- [X] T063 [P] [US3] Create `server/presenters/scim/group.ts` (Group resource in contracts/scim-api.md; `id` is the `ExternalGroup` id, `displayName` from `data-model.md ExternalGroup.displayName`, `members` omitted with `excludedAttributes=members`)
- [X] T064 [US3] Create `server/commands/scimGroupProvisioner.ts` with exported, JSDoc'd `create`, `replace`, `patch`, `remove`, `list`, `find`: `Group` named per `data-model.md Group.name` rule (truncated to `GroupValidation.maxNameLength`) with `createdById` from `data-model.md DirectoryConnection.createdById`, `Group.directoryConnectionId` set, linked `ExternalGroup` with `data-model.md ExternalGroup.externalId` (IdP `externalId`, else display name), `ExternalGroup.displayName`, `ExternalGroup.directoryConnectionId`; lock the `external_groups` row (`lock.of` ExternalGroup); resolve all member ids with one `teamId`-scoped `User.findAll` and fail with 400 `invalidValue` before any write if any is missing; apply adds/removes chunked at 1,000 in the same transaction with per-item events (`groups.add_user`/`groups.remove_user`, `source: "scim"`); `remove` destroys the `Group` with request context and the link (research R8, R17)
- [X] T065 [US3] Re-resolve roles inline for every affected directory-managed member inside the group transaction in `server/commands/scimGroupProvisioner.ts`, and for the user on every write in `server/commands/scimUserProvisioner.ts`, via `DirectoryRoleHelper.resolve` + `assertAdminProtection` + last-admin guard (any violation fails the whole request); emit `users.promote`/`users.demote` with `source: "scim"`
- [X] T066 [US3] Create `server/routes/scim/groups.ts` (`GET /Groups`, `GET /Groups/:id`, `POST`, `PUT`, `PATCH` → 200 or 204 with `excludedAttributes=members`, `DELETE` → 204) and register it in `server/routes/scim/index.ts`
- [X] T067 [P] [US3] Create `server/queues/tasks/DirectoryRoleReconcileTask.ts` (`BaseTask`, input `{ directoryConnectionId }`, pages `users WHERE directoryConnectionId` in batches of 500, one transaction per batch, skips and logs protected admins) per research R12
- [X] T068 [US3] Add `updateRoleSettings({ defaultRole, roleMapping, manageAdmins }, ctx)` to `server/models/DirectoryConnection.ts` enforcing the `data-model.md DirectoryConnection.roleMapping`, `DirectoryConnection.defaultRole` and `DirectoryConnection.manageAdmins` validation rules and scheduling `DirectoryRoleReconcileTask` with `afterCommit` + `scheduleOptional` and a per-connection `jobId` debounce (FR-021) (depends on T067)
- [X] T069 [P] [US3] Deny `update`, `addUser`/`removeUser`/`updateUser` membership edits and `delete` for groups with `data-model.md Group.directoryConnectionId` set while the connection is enabled in `server/policies/group.ts`, and make `groups.deleteAll` skip them and return an explanatory error message in `server/routes/api/groups/groups.ts`
- [X] T070 [P] [US3] Refuse `users.update_role` for directory-managed users while the connection is enabled (`403` "Managed by <IdP>") in `server/routes/api/users/users.ts` (or `server/policies/user.ts` if the role ability lives there)
- [X] T071 [P] [US3] Make `server/commands/groupsSyncer.ts` filter on `authenticationProviderId` and never read or change `ExternalGroup` rows with `data-model.md ExternalGroup.directoryConnectionId` set; add a regression case to `server/commands/groupsSyncer.test.ts`
- [X] T072 [P] [US3] Show the **Managed by <IdP>** badge and a read-only role control with tooltip in `app/scenes/Settings/components/UsersTable.tsx` and `app/menus/UserMenu.tsx` for directory-managed users while the connection is enabled (FR-019)
- [X] T073 [P] [US3] Show the **Managed by <IdP>** badge and disable rename, member add/remove and delete with an explanation for directory groups in `app/scenes/Settings/components/GroupsTable.tsx` and `app/scenes/Settings/GroupMembers.tsx`

**Checkpoint**: Groups and roles are driven by the directory; US1 and US2 still pass.

---

## Phase 6: User Story 4 - Helpdesk runs the connection without admin rights (Priority: P2)

**Goal**: Admins enable Directory Sync and grant the directory manager permission; admins and directory managers use **Settings → Directory sync** (Overview, Setup, Roles) to choose the IdP, generate/revoke tokens and edit non-admin role settings, without access to other admin settings.

**Independent Test**: As admin, enable Directory Sync and grant a member the permission via the API; as that member, generate a token and set the default role to Viewer; verify Admin mapping, `enabled:false`, `manageAdmins:true`, `users.updateDirectoryManager`, `teams.update`, `authenticationProviders.update` and `apiKeys.list` are refused.

### Tests for User Story 4

- [X] T074 [P] [US4] Write `server/routes/api/directoryConnections/directoryConnections.test.ts`: every row of the US4 quickstart scenarios (directory manager 403s, admin-only fields, token shown once, previous token 1 h, `revokeTokens` → both 401, `enabled:false` → tokens nulled and SCIM refused, events recorded with acting user and no secrets, API-key auth refused for token endpoints, 404 when not entitled or `DIRECTORY_SYNC_ENABLED=false`, overview counts)
- [X] T075 [P] [US4] Add `users.updateDirectoryManager` cases to `server/routes/api/users/users.test.ts`: admin-only, APP auth only, 404 outside team, 400 for suspended/guest, revocation effective on the target's next request

### Implementation for User Story 4

- [X] T076 [P] [US4] Create `server/presenters/directoryConnection.ts` per `data-model.md` §1 "Presenter" (never `DirectoryConnection.tokenHash` or `DirectoryConnection.previousTokenHash`; includes `overview` aggregates from `data-model.md` §5 "Overview aggregates" and the directory `groups` list from `ExternalGroup.displayName`)
- [X] T077 [P] [US4] Create `server/routes/api/directoryConnections/schema.ts` with Zod schemas for `info`, `update` (fields per contracts/internal-api.md; `idp` per `data-model.md DirectoryConnection.idp`, `defaultRole` per `DirectoryConnection.defaultRole`, `roleMapping` per `DirectoryConnection.roleMapping`), `generateToken`, `revokeTokens`
- [X] T078 [US4] Create `server/routes/api/directoryConnections/directoryConnections.ts` and `index.ts` implementing `directoryConnections.info|update|generateToken|revokeTokens` per contracts/internal-api.md (M vs A abilities, first enable creates the row with `data-model.md DirectoryConnection.createdById` = actor, disable calls `revokeTokens`, role fields via `updateRoleSettings`, `AuthenticationType.APP` and `RateLimiterStrategy.TenPerHour` on `generateToken`, events from `data-model.md` §7); register in `server/routes/api/index.ts` (depends on T076, T077)
- [X] T079 [US4] Add `users.updateDirectoryManager` (`{ id, enabled }`, admin-only via `administerDirectory`, `AuthenticationType.APP`) setting `data-model.md User.canManageDirectory` and recording `users.update_directory_manager` in `server/routes/api/users/users.ts` and `server/routes/api/users/schema.ts`
- [X] T080 [P] [US4] Include `manageDirectory` and `administerDirectory` team abilities in the policies returned by `auth.info` in `server/routes/api/auth/auth.ts`
- [X] T081 [P] [US4] Create `app/models/DirectoryConnection.ts` (fields from contracts/internal-api.md `DirectoryConnection`) and `app/stores/DirectoryConnectionsStore.ts` (`fetch` via `CoalescedFetch`, `update`, `generateToken` returning the plaintext token without storing it, `revokeTokens`), and register the store in `app/stores/RootStore.ts`
- [X] T082 [US4] Add the **Directory sync** entry (`settingsPath("directory-sync")`, "Workspace" group, visible when `can.manageDirectory`) to `app/hooks/useSettingsConfig.ts`, lazy-loading the scene
- [X] T083 [US4] Create `app/scenes/Settings/DirectorySync.tsx` with the accessible tab bar (`?tab=` URL state, `role="tablist"`/`role="tab"`/`aria-selected`) for Overview, Setup, Roles and Log per contracts/ui.md (Log tab renders a placeholder until US5)
- [X] T084 [P] [US4] Create `app/scenes/Settings/components/DirectorySync/Overview.tsx` (stat tiles: people provisioned, groups, last request with absolute-time tooltip, errors in the last 24 hours linking to the Log tab filtered by errors)
- [X] T085 [P] [US4] Create `app/scenes/Settings/components/DirectorySync/Setup.tsx` (IdP select with help text, read-only base URL with **Copy**, token "…last4, created <date>", **Generate token**, **Revoke now** destructive confirm) and `app/scenes/Settings/components/DirectorySync/TokenDialog.tsx` (token shown once with **Copy** and the one-hour note)
- [X] T086 [P] [US4] Create `app/scenes/Settings/components/DirectorySync/Roles.tsx` (default role select, role-mapping table with directory group picker, Admin options disabled for non-admins or when `manageAdmins` is off, admin-only **Allow the directory to manage admins** switch with warning notice)
- [X] T087 [P] [US4] Add the admin-only **Directory sync** toggle with description and disable confirmation dialog from contracts/ui.md to `app/scenes/Settings/Authentication.tsx`
- [X] T088 [P] [US4] Add the admin-only **Allow managing directory sync** / **Remove directory sync access** action (hidden for guests and suspended users) calling `users.updateDirectoryManager` in `app/menus/UserMenu.tsx` (or `app/actions/definitions/users.tsx` if user actions live there)

**Checkpoint**: A non-admin directory manager can connect an IdP end to end (SC-004).

---

## Phase 7: User Story 5 - Troubleshoot a failed sync from the log (Priority: P3)

**Goal**: Admins and directory managers filter, open and download redacted sync log entries; entries older than 30 days are deleted nightly.

**Independent Test**: Send a valid and an invalid SCIM request, call `directorySyncLogs.list` with `status: "4xx"`, open the entry with `directorySyncLogs.info`, verify `Authorization` and `password` show `[REDACTED]`, and verify `directorySyncLogs.export` deep-equals the filtered list; a plain member gets 403.

> **Dependency**: The Log tab UI (T096, T097) plugs into `app/scenes/Settings/DirectorySync.tsx` from US4 (T083). The server-side work has no dependency on US4.

### Tests for User Story 5

- [X] T089 [P] [US5] Write `server/routes/scim/log.test.ts`: a row is written for a successful request, a 401 with a resolvable-but-expired previous token connection, a 429 and a 400 `invalidSyntax` with raw body; stored rows contain no token or `password` value (search the raw JSON); unknown tokens write no row; logging failure does not change the response
- [X] T090 [P] [US5] Write `server/routes/api/directorySyncLogs/directorySyncLogs.test.ts`: filters by status class, exact status, method, resource, email and externalId (subjects) separately and combined (`Op.and`), newest first, `info` 404 for another team's entry, `export` deep-equals the list rows and caps at 10,000 with 400, plain member refused
- [X] T091 [P] [US5] Write `server/queues/tasks/CleanupDirectorySyncLogsTask.test.ts`: rows older than 30 days deleted, newer rows kept

### Implementation for User Story 5

- [X] T092 [P] [US5] Create `server/presenters/directorySyncLog.ts` returning the `DirectorySyncLogEntry` shape from contracts/internal-api.md (fields from `data-model.md DirectorySyncLog.*`, already redacted at storage)
- [X] T093 [P] [US5] Create `server/routes/api/directorySyncLogs/schema.ts` (filters per contracts/internal-api.md; `method` per `data-model.md DirectorySyncLog.method`, `resource` per `DirectorySyncLog.resource`, `query` lowercased and matched against `DirectorySyncLog.subjects`; list `limit ≤ 100`)
- [X] T094 [US5] Create `server/routes/api/directorySyncLogs/directorySyncLogs.ts` and `index.ts` implementing `directorySyncLogs.list` (with `pagination()`), `info` and `export` (`RateLimiterStrategy.TenPerMinute`, 10,000-entry cap) behind `manageDirectory`, scoped to the actor's team and connection, with a shared where-builder so export and list return identical rows; register in `server/routes/api/index.ts` (depends on T092, T093)
- [X] T095 [P] [US5] Create `server/queues/tasks/CleanupDirectorySyncLogsTask.ts` (daily `CronTask`, partitioned like `plugins/webhooks/server/tasks/CleanupWebhookDeliveriesTask.ts`) deleting rows where `data-model.md DirectorySyncLog.createdAt` is older than 30 days (FR-040)
- [X] T096 [US5] Create `app/scenes/Settings/components/DirectorySync/Log.tsx` (status/method/resource filters and "Email or external ID" search, paginated semantic `<table>` of Time, Method, Path, colored Status badge, Duration using stable row props, **Download** saving `directory-sync-log-<date>.json` from `directorySyncLogs.export`) and wire it into the Log tab of `app/scenes/Settings/DirectorySync.tsx`
- [X] T097 [P] [US5] Create `app/scenes/Settings/components/DirectorySync/LogEntryDrawer.tsx` (focus-trapped drawer showing request headers, request body or raw body, and response body as formatted JSON)

**Checkpoint**: Support cases can be triaged from the log; no secrets are stored or exported (SC-007).

---

## Phase 8: User Story 6 - Directory changes to profile and email (Priority: P3)

**Goal**: IdP changes to name, title, photo and email update the account immediately; email changes notify both addresses and refuse conflicts; name and email are read-only in Outline while managed.

**Independent Test**: PATCH a managed user's `name.givenName`, `title` and `emails[type eq "work"].value`; verify the response and DB reflect the new values, `DirectoryEmailChangedEmail` goes to the new address and `EmailUpdatedEmail` to the old one, a taken email returns 409 with nothing changed, and `users.update` name / `users.updateEmail` are refused.

### Tests for User Story 6

- [X] T098 [P] [US6] Write the US6 section of `server/routes/scim/users.test.ts`: scenarios US6-1 to US6-3 via PATCH (with and without path) and PUT, reload rows to verify persistence, email-change notifications to both addresses with no sign-in link, 409 `uniqueness` for an email taken in the same workspace (case-insensitive) leaving the row unchanged, and an email taken only in another workspace succeeding
- [X] T099 [P] [US6] Add cases to `server/routes/api/users/users.test.ts`: `users.update` name and `users.updateEmail` refused for directory-managed users while the connection is enabled, allowed after it is disabled, own preferences still editable

### Implementation for User Story 6

- [X] T100 [US6] Implement profile updates in replace and patch paths of `server/commands/scimUserProvisioner.ts`: name per `data-model.md User.name` (§2 validation rules), `data-model.md User.title` (truncate per its rule), photo change → avatar task from T054; emit `users.update` with `source: "scim"`
- [X] T101 [US6] Implement email change in `server/commands/scimUserProvisioner.ts`: under the per-email advisory lock, check `lower(email)` within `teamId` excluding self per `data-model.md User.email` (409 `uniqueness`), update immediately, and schedule `DirectoryEmailChangedEmail` to the new address and existing `server/emails/templates/EmailUpdatedEmail.tsx` to the old address with `afterCommit` + `scheduleOptional` (research R15)
- [X] T102 [P] [US6] Create `server/emails/templates/DirectoryEmailChangedEmail.tsx` (heading "Your Outline sign-in email changed" using `env.APP_NAME`, workspace URL only, no sign-in link)
- [X] T103 [P] [US6] Refuse `users.update` `name` changes and `users.updateEmail` (including the confirmation flow) for directory-managed users while the connection is enabled (`403` "Managed by <IdP>") in `server/routes/api/users/users.ts`
- [X] T104 [P] [US6] Make name and email read-only with the "Managed by <IdP>" tooltip for directory-managed rows while enabled in `app/scenes/Settings/components/UsersTable.tsx` and `app/menus/UserMenu.tsx`
- [X] T105 [P] [US6] Show `title` under the name in `app/components/UserHoverCard.tsx` and on the profile card, without revealing the IdP to regular members

**Checkpoint**: All six stories are independently functional.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Hardening and validation across stories

- [X] T106 [P] Add a cross-workspace sweep to `server/routes/scim/users.test.ts` and `server/routes/scim/groups.test.ts`: workspace A's token with workspace B's user ids, group ids, member ids and filters on every route → 404 / empty ListResponse / 400 and workspace B rows reloaded unchanged (SC-008)
- [X] T107 [P] Verify every SCIM write emits events with null `actorId` and `data: { source: "scim", directoryConnectionId }` and every settings change records the acting user, adding missing assertions to `server/routes/scim/users.test.ts` and `server/routes/api/directoryConnections/directoryConnections.test.ts` (FR-009)
- [X] T108 Run IdP validator dry runs (Okta, Entra, JumpCloud, OneLogin request shapes) against `/scim/v2` using quickstart.md §2 and fix discovered gaps in `server/routes/scim/schema.ts` and `server/utils/scim/patch.ts` (SC-002)
- [X] T109 Run every spec listed in quickstart.md §1 with `yarn test <file>`, then `yarn tsc`, `yarn lint` and `yarn format`, fixing issues in the touched files
- [X] T110 Walk through quickstart.md §2–§4 manually (or with the `verify-outline` skill) including the `DIRECTORY_SYNC_ENABLED=false` hide switch, and fix any deviations in the affected files
  - Note: The `verify-outline` browser run could not start in this environment (no `rsync`, no Playwright Chromium). The §2–§4 HTTP steps, including the `DIRECTORY_SYNC_ENABLED=false` hide switch (404s and `manageDirectory`/`administerDirectory` false in `auth.info`), are covered by `server/routes/scim/idp.test.ts`, `server/routes/scim/auth.test.ts` and `server/routes/api/directoryConnections/directoryConnections.test.ts`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; T002–T005 run in parallel after or alongside T001
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories. Migrations T007, T009, T010 depend on T006; T015 depends on T011/T012; T030 depends on T023/T028; T034 on T012/T024; T037 on T031–T034/T036; T038 on T037
- **User Stories (Phase 3+)**: All depend on Foundational
- **Polish (Phase 9)**: Depends on the desired user stories

### User Story Dependencies

- **US1 (P1)**: After Foundational. No story dependency (tests use factory-built managed users). Creates `server/commands/scimUserProvisioner.ts` and `server/routes/scim/users.ts`, which later stories extend.
- **US2 (P1)**: After Foundational. Extends US1's provisioner and users route (same files, so implement after US1 or coordinate). Reactivation welcome (T057) connects to US1's `setActive`.
- **US3 (P2)**: After Foundational. T065 touches `scimUserProvisioner.ts` (sequence after US1/US2 work in that file). Mapping changes are exercised through the model method (T068) so it is testable without US4.
- **US4 (P2)**: After Foundational. Uses `updateRoleSettings` from US3 (T068) for role fields; without US3, implement `idp`, `enabled`, tokens and manager grants first.
- **US5 (P3)**: Server work after Foundational only. Log tab UI depends on US4's scene (T083).
- **US6 (P3)**: After US2 (extends replace/patch paths and the avatar hook in `scimUserProvisioner.ts`).

### Within Each User Story

- Tests first and failing, then presenters/models, then commands, then routes, then UI
- Same-file tasks (`scimUserProvisioner.ts`, `server/routes/scim/users.ts`, `server/routes/api/users/users.ts`, `UsersTable.tsx`, `UserMenu.tsx`) are sequential across stories

### Parallel Opportunities

- Phase 1: T002–T005
- Phase 2: T008 with T007/T009/T010 after T006; T012–T014, T016; T018–T029 (utilities, policies, presenters and their tests); T031–T033, T035
- US1: T040, T041, T044, T047
- US2: T048–T050, T055, T056, T059
- US3: T060–T063, T067, T069–T073
- US4: T074–T077, T080, T081, T084–T088
- US5: T089–T093, T095, T097
- US6: T098, T099, T102–T105
- Once Foundational is done, US4 server tasks and US5 server tasks can proceed in parallel with US1/US2

---

## Parallel Example: User Story 1

```bash
# Tests and independent files together:
Task: "Write US1 section of server/routes/scim/users.test.ts"
Task: "Create server/presenters/scim/user.ts"
Task: "Create DirectoryAccessRevokedNotificationTask.ts and DirectoryAccessRevokedEmail.tsx"
Task: "Show 'Suspended by <IdP>' in app/scenes/Settings/components/UsersTable.tsx"
```

## Parallel Example: User Story 2

```bash
Task: "Write US2 section of server/routes/scim/users.test.ts"
Task: "Write server/routes/auth/directoryWelcome.test.ts"
Task: "Add User#getDirectoryWelcomeToken in server/models/User.ts"
Task: "Create server/emails/templates/DirectoryWelcomeEmail.tsx"
Task: "Login email prefill and welcome-expired notice in app/scenes/Login/Login.tsx"
```

## Parallel Example: User Story 3

```bash
Task: "Write server/routes/scim/groups.test.ts"
Task: "Write server/queues/tasks/DirectoryRoleReconcileTask.test.ts"
Task: "Create server/presenters/scim/group.ts"
Task: "Create server/queues/tasks/DirectoryRoleReconcileTask.ts"
Task: "Deny edits to directory groups in server/policies/group.ts"
Task: "Exclude directory-linked groups in server/commands/groupsSyncer.ts"
```

## Parallel Example: User Story 4

```bash
Task: "Create server/presenters/directoryConnection.ts"
Task: "Create server/routes/api/directoryConnections/schema.ts"
Task: "Create app/models/DirectoryConnection.ts and app/stores/DirectoryConnectionsStore.ts"
Task: "Create Overview.tsx, Setup.tsx + TokenDialog.tsx, Roles.tsx"
```

## Parallel Example: User Story 5

```bash
Task: "Write server/routes/scim/log.test.ts"
Task: "Write server/routes/api/directorySyncLogs/directorySyncLogs.test.ts"
Task: "Create server/queues/tasks/CleanupDirectorySyncLogsTask.ts"
Task: "Create app/scenes/Settings/components/DirectorySync/LogEntryDrawer.tsx"
```

## Parallel Example: User Story 6

```bash
Task: "Create server/emails/templates/DirectoryEmailChangedEmail.tsx"
Task: "Refuse name/email edits in server/routes/api/users/users.ts"
Task: "Show title in app/components/UserHoverCard.tsx"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: US1 (deprovisioning)
4. **STOP and VALIDATE**: run `server/routes/scim/users.test.ts` (US1 section) and `server/routes/scim/auth.test.ts`
5. Tokens can be generated through the model for early pilots; the settings UI arrives with US4

### Incremental Delivery

1. Setup + Foundational → SCIM endpoint authenticates, rate-limits, logs and answers discovery
2. US1 → deprovisioning (MVP)
3. US2 → provisioning + welcome (full P1 lifecycle; IdP create/read/list validators pass)
4. US3 → groups and role mapping
5. US4 → self-service settings for admins and directory managers
6. US5 → log viewer, export and retention
7. US6 → profile and email updates
8. Polish → cross-workspace sweep, IdP validator dry runs, `yarn tsc`/`yarn lint`

### Parallel Team Strategy

1. Team completes Setup + Foundational together
2. Then: Developer A takes US1 → US2 → US6 (all in `scimUserProvisioner.ts`); Developer B takes US3; Developer C takes US4 → US5 (API and settings UI)

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps each task to a spec user story for traceability
- Follow AGENTS.md throughout: no `any`, JSDoc on exports, named exports, early returns, `afterCommit` + non-fatal scheduling for side effects, `LOCK.NO_KEY_UPDATE` with `lock.of`, replace JSON attributes instead of mutating, translations via `t()` only, no new Markdown files outside `specs/`
- Commit after each task or logical group; stop at any checkpoint to validate a story independently
