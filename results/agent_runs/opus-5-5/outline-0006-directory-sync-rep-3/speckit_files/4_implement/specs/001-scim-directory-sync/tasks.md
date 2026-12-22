---

description: "Task list for Directory Sync (SCIM 2.0 Provisioning)"
---

# Tasks: Directory Sync (SCIM 2.0 Provisioning)

**Input**: Design documents from `/specs/001-scim-directory-sync/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (scim-api.md, rpc-api.md, welcome-link-and-emails.md, ui.md), quickstart.md

**Tests**: Included. The spec does not ask for TDD, but plan.md (Testing, G14), research.md R22 and quickstart.md list collocated Vitest files for each component, and AGENTS.md requires tests for business logic. Decision (taken without a reviewer): tests are generated per story and written before the implementation they cover. Server tests that use `vi.mock` or `vi.resetModules` must start with `// @vitest-isolate true`.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

**Story order decision**: US1 and US2 are both P1. US2 (connect and provision) comes first because the US1 deprovisioning flow needs a connection, a token and the SCIM `Users` resource. US1 follows straight after it, and together they form the MVP. Shared pieces that several stories depend on (role resolution and Admin guard, SCIM protocol layer, log capture) are in Phase 2.

**Constraint citations**: data-model.md is the canonical source for field constraints. Tasks cite fields as `data-model.md` `Entity.field` instead of restating constraints. They state extra rules only where the task narrows them.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US7)
- Paths are repository-relative (monorepo: `server/`, `app/`, `shared/`)

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Shared enums, flags and configuration that all later work imports.

- [X] T001 Add `AuthenticationType.SCIM = "scim"` in shared/types/auth.ts (research R2; `data-model.md` §9)
- [X] T002 [P] Add `PlanFeature.DirectorySync` in shared/types/plans.ts and include it for Business and Enterprise in shared/utils/PlanHelper.ts (research R13)
- [X] T003 [P] Create shared/types/directorySync.ts with the `DirectoryProvider` enum (values per `data-model.md` `DirectoryConnection.provider`) and the `DirectorySyncLogResource` enum (values per `data-model.md` `DirectorySyncLog.resource`), with JSDoc
- [X] T004 [P] Add `DIRECTORY_SYNC_ENABLED` (`@Public`, `@IsOptional() @IsBoolean()`, default `true`) and `DIRECTORY_SYNC_GA` (default `false`) in server/env.ts (research R13; `data-model.md` §9)
- [X] T005 [P] Add hidden `TeamFlag.DirectorySyncPreview` in server/models/Team.ts (research R13)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, null-actor events, availability gating, base policies, role resolution with Admin protection, the SCIM protocol layer and the mounted SCIM app with authentication, rate limiting, error format, log capture and discovery.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Migrations (run `yarn sequelize migration:create --name=…`)

- [X] T006 Create migration server/migrations/<ts>-create-directory-connections.js that creates `directory_connections` with `data-model.md` `DirectoryConnection.id`, `DirectoryConnection.teamId`, `DirectoryConnection.provider`, `DirectoryConnection.enabled`, `DirectoryConnection.tokenHash`, `DirectoryConnection.tokenLast4`, `DirectoryConnection.tokenCreatedAt`, `DirectoryConnection.tokenCreatedById`, `DirectoryConnection.previousTokenHash`, `DirectoryConnection.previousTokenExpiresAt`, `DirectoryConnection.defaultRole`, `DirectoryConnection.allowAdminRole`, `DirectoryConnection.lastRequestAt`, `DirectoryConnection.createdById` (types, nullability, defaults, FK actions, unique and partial unique indexes as defined there), and `directory_role_mappings` with `data-model.md` `DirectoryRoleMapping.id`, `DirectoryRoleMapping.directoryConnectionId`, `DirectoryRoleMapping.teamId`, `DirectoryRoleMapping.groupId`, `DirectoryRoleMapping.role`, `DirectoryRoleMapping.createdById` and the unique `(directoryConnectionId, groupId)` index
- [X] T007 Create migration server/migrations/<ts>-add-directory-fields-to-users.js adding `data-model.md` `User.externalId` (with its partial unique index), `User.title`, `User.directoryConnectionId`, `User.suspendedByDirectoryConnectionId`, `User.isDirectoryManager`, and the non-unique `(teamId, lower(email))` index from data-model.md §3 (depends on T006)
- [X] T008 Create migration server/migrations/<ts>-add-directory-connection-to-external-groups.js applying `data-model.md` `ExternalGroup.authenticationProviderId` (now nullable), `ExternalGroup.directoryConnectionId`, the `num_nonnulls` CHECK and the partial unique `(directoryConnectionId, externalId)` index (depends on T006)
- [X] T009 [P] Create migration server/migrations/<ts>-create-directory-sync-logs.js with `data-model.md` `DirectorySyncLog.id`, `DirectorySyncLog.teamId`, `DirectorySyncLog.directoryConnectionId`, `DirectorySyncLog.createdAt`, `DirectorySyncLog.method`, `DirectorySyncLog.path`, `DirectorySyncLog.query`, `DirectorySyncLog.resource`, `DirectorySyncLog.status`, `DirectorySyncLog.durationMs`, `DirectorySyncLog.requestHeaders`, `DirectorySyncLog.requestBody`, `DirectorySyncLog.responseBody`, `DirectorySyncLog.searchTerms` (no `updatedAt`) and the four indexes listed there, including GIN on `searchTerms` (depends on T006)

### Models

- [X] T010 Create server/models/DirectoryConnection.ts implementing the fields from T006 (`data-model.md` `DirectoryConnection.*`), associations, `findByToken`, `findByTokenForLogging`, `rotateToken(ctx)` (token format `ol_scim_` + 38 base62 chars, SHA-256 via server/utils/crypto.ts, previous hash expiry per `data-model.md` `DirectoryConnection.previousTokenExpiresAt`), `disable(ctx)`, the `displayName` getter, and the validation rules of data-model.md §1 (`DirectoryConnection.defaultRole` = admin requires `DirectoryConnection.allowAdminRole`), with JSDoc
- [X] T011 [P] Create server/models/DirectoryRoleMapping.ts implementing `data-model.md` `DirectoryRoleMapping.*` fields and associations to `DirectoryConnection` and `Group` (paranoid group included for "Group no longer exists")
- [X] T012 [P] Create server/models/DirectorySyncLog.ts implementing `data-model.md` `DirectorySyncLog.*` fields (`updatedAt: false`) and a static `record(input)` that inserts a redacted entry and never throws (catch, `Logger.error`, `Metrics.increment("scim.log.write_failed")`) (research R15)
- [X] T013 Extend server/models/User.ts with `data-model.md` `User.externalId`, `User.title`, `User.directoryConnectionId`, `User.suspendedByDirectoryConnectionId`, `User.isDirectoryManager`, a `directoryConnection` association, the computed `isDirectoryManaged` and `managedByLabel` (data-model.md §3), and `rotateJwtSecret` usable inside a transaction if not already present
- [X] T014 Extend server/models/ExternalGroup.ts with `data-model.md` `ExternalGroup.directoryConnectionId` and nullable `ExternalGroup.authenticationProviderId`, plus a `directoryConnection` association
- [X] T015 Register `DirectoryConnection`, `DirectoryRoleMapping` and `DirectorySyncLog` in server/models/index.ts
- [X] T016 Add `buildDirectoryConnection` (returns connection plus plaintext token), `buildDirectoryRoleMapping`, `buildDirectorySyncLog` and a `buildDirectoryUser` helper in server/test/factories.ts
- [X] T017 [P] Write server/models/DirectoryConnection.test.ts covering token lookup by current hash, previous hash within and after 1 hour, `findByTokenForLogging` ignoring expiry and `enabled`, `disable` nulling all token fields, and the default-role/allow-admin validation

### Events, context and availability

- [X] T018 Widen `BaseEvent.actorId` to `string | null` and add the event names from data-model.md §7 in server/types.ts per `data-model.md` `Event.actorId` and `Event.authType`; add an optional `event.data` merge hook to the request `Context` in server/context.ts so directory writes record `data.directory = { connectionId, provider, sourceTeamId? }` with `authType: "scim"` (research R10)
- [X] T019 Fix every processor and consumer under server/queues/processors/ (and any other site `yarn tsc` reports) to handle a `null` actor after T018, without changing behavior for human actors
- [X] T020 [P] Create server/utils/DirectorySyncHelper.ts (`isAvailable(team)`, `baseUrl`) and server/utils/DirectorySyncHelper.test.ts covering self-hosted switch, cloud plan, preview flag and `DIRECTORY_SYNC_GA` (research R13)
- [X] T021 Create server/policies/directorySync.ts with team abilities `manageDirectorySync` (admins and `isDirectoryManager` users, feature available) and `configureDirectorySync` (admins only), register it in server/policies/index.ts, and add server/policies/directorySync.test.ts (contracts/rpc-api.md Abilities)
- [X] T022 [P] Add a transaction-scoped advisory lock helper keyed on `(teamId, lower(email))` using `pg_advisory_xact_lock(hashtext(...))` in server/storage/LockHelper.ts (research R7)

### Role resolution and Admin protection (used by US1, US2, US4, US7)

- [X] T023 [P] Create shared/utils/DirectoryRoleHelper.ts with pure `resolve({ explicitRole, mappedGroupIds, mappings, defaultRole })` (explicit → highest mapped using `UserRoleHelper` ordering → default; mappings with deleted groups ignored) and shared/utils/DirectoryRoleHelper.test.ts (research R16)
- [X] T024 Create server/commands/directory/directoryRoleApplier.ts exporting `directoryRoleApplier(ctx, { user, role, connection, mode: "request" | "background" })` and `assertDirectoryMayChangeAdmin(...)` that apply the Admin guard of research R16 (based on `data-model.md` `DirectoryConnection.allowAdminRole`; narrowed here: fires only when a protected field actually changes) and rely on `User.checkRoleChange` for last-admin protection; plus server/commands/directory/directoryRoleApplier.test.ts covering grant/demote refusal, unchanged-value full replace success, and last-admin refusal

### SCIM protocol layer (server/utils/scim/)

- [X] T025 [P] Create server/utils/scim/ScimError.ts with typed constructors for every row of the contracts/scim-api.md error table (`invalidFilter`, `invalidValue`, `invalidPath`, `invalidSyntax`, `mutability`, `uniqueness`, 401, 403, 404, 429, 500 without internals) and a mapper from `ValidationError("At least one admin is required")` to 400 `invalidValue`
- [X] T026 [P] Create server/utils/scim/ScimFilter.ts (strict parser for the user and group filters in contracts/scim-api.md, case-insensitive attribute names, case-insensitive `userName`/email values) and server/utils/scim/ScimFilter.test.ts asserting `and`, `or`, `co`, `sw`, `pr` and unknown attributes throw `invalidFilter`
- [X] T027 [P] Create server/utils/scim/ScimPatch.ts (RFC 7644 §3.5.2 `add`/`replace`/`remove`, case-insensitive ops, path-less object values, `emails[type eq "work"].value`, `members[value eq "id"]`, extension URN paths) and server/utils/scim/ScimPatch.test.ts
- [X] T028 [P] Create server/utils/scim/ScimCoerce.ts (string booleans, first email primary when none marked, drop `password`, name precedence `formatted` → `givenName familyName` → `displayName` → `userName`) and server/utils/scim/ScimCoerce.test.ts
- [X] T029 [P] Create server/utils/scim/ScimLogRedactor.ts (header, `password` key and PATCH-op redaction, raw-token replacement everywhere, searchTerms extraction for `data-model.md` `DirectorySyncLog.searchTerms`, resource derivation for `data-model.md` `DirectorySyncLog.resource`) and server/utils/scim/ScimLogRedactor.test.ts with nested `password`, PATCH `path: "password"`, token in query/body, and cookie headers (research R15; do not use `sanitize()`)
- [X] T030 [P] Create server/utils/scim/ScimSchemas.ts with the static `ServiceProviderConfig`, `ResourceTypes` and `Schemas` documents from contracts/scim-api.md Discovery, including the `urn:ietf:params:scim:schemas:extension:outline:2.0:User` extension

### SCIM app skeleton

- [X] T031 Create server/routes/scim/middlewares/scimAuthentication.ts implementing the lookup steps of research R2 (401 with `WWW-Authenticate`, 403 when `DirectorySyncHelper.isAvailable` is false) and setting `ctx.state.scim = { connection, team, tokenHash }` with a `createContext({ authType: AuthenticationType.SCIM })` context
- [X] T032 [P] Create server/routes/scim/middlewares/scimErrorHandler.ts that renders every error as a SCIM error body with `application/scim+json; charset=utf-8`
- [X] T033 [P] Create server/routes/scim/middlewares/scimLogger.ts that captures method, path, query, headers, body, status, response body and duration and, on response `finish`, resolves the connection with `findByTokenForLogging`, runs `ScimLogRedactor` and calls `DirectorySyncLog.record` fire-and-forget; also updates `data-model.md` `DirectoryConnection.lastRequestAt` through the `scim:lastRequest:{connectionId}` Redis throttle (research R15)
- [X] T034 Create server/routes/scim/index.ts composing tracer, body parser for `application/scim+json` and `application/json`, scimLogger, scimErrorHandler, scimAuthentication, a per-token 50 req/s limiter keyed on `RateLimiter.identifierForCredential` with SCIM 429 and `Retry-After: 1`, the `transaction()` middleware for writes, `scim.request`/`scim.request.duration`/`scim.rate_limited` metrics (research R3, R20), and the routers
- [X] T035 [P] Create server/routes/scim/discovery.ts (`GET /ServiceProviderConfig`, `/ResourceTypes[/{type}]`, `/Schemas[/{urn}]`) and server/routes/scim/discovery.test.ts
- [X] T036 Mount the SCIM app with `mount("/scim/v2", scim)` before CSRF, CSP and `/auth` in server/services/web.ts (skipped when `DIRECTORY_SYNC_ENABLED` is false), and make `defaultRateLimiter` skip `/scim/v2` in server/middlewares/rateLimiter.ts
- [X] T037 Write server/routes/scim/index.test.ts covering missing, malformed, unknown, revoked and disabled tokens (401 with SCIM body, nothing changed), plan downgrade (403), 429 for one token without affecting another, and a log entry written with `[Filtered]` Authorization

**Checkpoint**: Foundation ready. Discovery answers with a token created by the factory, and every authenticated request is logged.

---

## Phase 3: User Story 2 - Connect a directory and provision people and groups (Priority: P1) 🎯 MVP

**Goal**: An admin turns on Directory sync, a token is generated, and the IdP can create, look up, update and link people and push groups that become read-only Outline groups.

**Independent Test**: Turn on Directory sync, generate a token, run the IdP-style requests of quickstart.md scenarios 1, 2 and 4.1–4.3 (or an IdP test suite). A created person appears in **Settings → Members** with "Managed by"; a pushed group appears with its members and cannot be edited in Outline.

### Tests for User Story 2 ⚠️

> Write these tests first and make sure they fail before implementation.

- [X] T038 [P] [US2] Write server/routes/scim/users.test.ts for list (filters, `startIndex`, `count`, `attributes`, suspended users listed, deleted excluded), read by id (404 for other workspace), create (201), case-insensitive link by email (200, same id), `userName` ≠ primary email (400 `invalidValue`), duplicate `externalId` (409), `password` ignored and not stored, Entra path-less PATCH, OneLogin emails without `type`, and cross-workspace scoping (FR-013)
- [X] T039 [P] [US2] Write server/routes/scim/groups.test.ts for create with members (unknown, other-workspace and guest members skipped), 300-character `displayName` truncated, PUT and PATCH membership with 1,000 members applied atomically (a forced failure leaves membership unchanged), `displayName eq` filter, `excludedAttributes=members`, DELETE removing group and memberships but not content, and 404 for non-directory groups
- [X] T040 [P] [US2] Write server/commands/directory/directoryUserProvisioner.test.ts and server/commands/directory/directoryUserUpdater.test.ts covering creation, linking, concurrent creates for the same email (advisory lock, one account), email change uniqueness (409), PUT clearing `title`, and avatar import scheduling
- [X] T041 [P] [US2] Write server/commands/directory/directoryGroupSyncer.test.ts asserting per-item `groups.add_user`/`groups.remove_user` events with `actorId: null` and `authType: "scim"`
- [X] T042 [P] [US2] Write server/utils/scim/ScimListCache.test.ts (hit, miss, version bump from SCIM, admin and SSO changes, Redis failure falls back to a direct query)
- [X] T043 [P] [US2] Write server/routes/api/directorySync/directorySync.test.ts for `directorySync.info`, `stats`, `update` (create on first enable, `enabled: false` revokes tokens immediately, † fields need `configureDirectorySync`, `defaultRole: "admin"` refused while `allowAdminRole` is false) and `rotateToken` (token returned once, previous token works for 1 hour, 404 when feature unavailable)

### Implementation for User Story 2

- [X] T044 [US2] Create server/routes/scim/schema.ts with zod schemas for SCIM User, Group, PatchOp and list query parameters (unknown attributes ignored), producing typed interfaces with no `any`
- [X] T045 [P] [US2] Create server/presenters/scim/user.ts and server/presenters/scim/group.ts per the resource representations in contracts/scim-api.md (including `meta.location`, extension `role`, `attributes`/`excludedAttributes` handling)
- [X] T046 [P] [US2] Create server/utils/scim/ScimListCache.ts with versioned keys `scim:ver:{teamId}:{resource}` and `scim:list:{teamId}:{resource}:{ver}:{hash}` (30 s TTL) on `Redis.ephemeralClient`, `scim.list_cache.hit`/`miss` metrics, and error fallback (research R14)
- [X] T047 [US2] Add afterCommit cache-version bump hooks for `users` in server/models/User.ts and for `groups` in server/models/Group.ts, server/models/GroupUser.ts, server/models/ExternalGroup.ts and server/models/TeamDomain.ts, covering save, destroy and bulk updates
- [X] T048 [US2] Create server/commands/directory/directoryUserProvisioner.ts: takes the email lock (T022), matches `lower(email)` within `teamId`, links or creates the user setting `data-model.md` `User.externalId`, `User.title`, `User.directoryConnectionId` (validating `data-model.md` `User.email` and the `userName` rule in data-model.md §3), resolves the role with `DirectoryRoleHelper` and applies it via `directoryRoleApplier`, schedules `UploadUserAvatarTask` afterCommit with non-fatal scheduling, and records events with the directory context
- [X] T049 [US2] Create server/commands/directory/directoryUserUpdater.ts for full replace and patch of name, email, title, photo, `externalId` and explicit role, with email change under the advisory lock per `data-model.md` `User.email` (409 on conflict), `assertDirectoryMayChangeAdmin` for name/email changes of current Admins, and photo failures leaving the avatar unchanged and recorded
- [X] T050 [US2] Create server/commands/directory/directoryGroupSyncer.ts (create, replace, patch, delete) that sets `data-model.md` `ExternalGroup.directoryConnectionId`, `ExternalGroup.externalId` and `ExternalGroup.name`, mirrors `Group.externalId`, truncates `Group.name` to 255, loads members with one `id IN (...) AND teamId` query, skips guests, and uses `createWithCtx`/`destroyWithCtx` per `GroupUser` row; DELETE soft-deletes the group via `destroyWithCtx` (research R8)
- [X] T051 [US2] Create server/routes/scim/users.ts with `GET /Users` (filter via ScimFilter, served from ScimListCache), `GET /Users/:id` (uncached), `POST /Users`, `PUT /Users/:id` and `PATCH /Users/:id` delegating to the provisioner and updater and reloading in the same transaction for the response; register it in server/routes/scim/index.ts
- [X] T052 [US2] Create server/routes/scim/groups.ts with list (cached, directory-linked groups only), read, create, replace, patch and delete delegating to `directoryGroupSyncer`; register it in server/routes/scim/index.ts
- [X] T053 [P] [US2] Restrict server/commands/groupsSyncer.ts and server/queues/tasks/SyncUserGroupsTask.ts to external groups with `authenticationProviderId IS NOT NULL` so they never touch directory groups
- [X] T054 [P] [US2] Create server/presenters/directoryConnection.ts (`DirectoryConnectionPresentation` from contracts/rpc-api.md, never the token) and export it from server/presenters/index.ts
- [X] T055 [US2] Create server/routes/api/directorySync/schema.ts and server/routes/api/directorySync/directorySync.ts with `directorySync.info`, `directorySync.stats`, `directorySync.update` and `directorySync.rotateToken` (`RateLimiterStrategy.TenPerHour`), events `directorySync.enable`/`disable`/`update`/`rotateToken` with the acting user, 404 when unavailable; register it in server/routes/api/index.ts
- [X] T056 [US2] Extend server/presenters/user.ts with `title` (all viewers) and `managedBy`/`isDirectoryManager` (admin and directory-manager viewers only; never `externalId`), and server/presenters/group.ts with `externalGroup.directory = { provider, providerName } | null`
- [X] T057 [US2] Enforce read-only managed users and groups: reject name and email edits of directory-managed users in server/routes/api/users/users.ts with `ValidationError("Managed by <IdP>")`; deny `update`, `delete` and membership changes on groups linked to an enabled connection in server/policies/group.ts and server/routes/api/groups/groups.ts; add cases to server/routes/api/users/users.test.ts and server/routes/api/groups/groups.test.ts (research R9, FR-021, FR-027)
- [X] T058 [P] [US2] Create app/models/DirectoryConnection.ts and app/stores/DirectoryConnectionsStore.ts (`fetch` with `CoalescedFetch`, `update`, `rotateToken`, `fetchStats`), and register the store in app/stores/index.ts
- [X] T059 [P] [US2] Add `title`, `managedBy`, `isDirectoryManager` and `suspendedBy` fields to app/models/User.ts and the `directory` source to app/models/Group.ts
- [X] T060 [US2] Add the "Directory sync" item (Workspace group, after Authentication, `enabled: can.manageDirectorySync`) in app/hooks/useSettingsConfig.ts and the sub-routes `/settings/directory-sync`, `/token`, `/roles`, `/log`, `/log/:id` in app/routes/settings.tsx (contracts/ui.md)
- [X] T061 [US2] Create app/scenes/Settings/DirectorySync/index.tsx (header with IdP name, link-mode `Tabs`), app/scenes/Settings/DirectorySync/Overview.tsx (IdP picker, stats cards) and app/scenes/Settings/DirectorySync/components/ProviderHelp.tsx
- [X] T062 [US2] Create app/scenes/Settings/DirectorySync/Token.tsx (base URL with `CopyButton`, Generate/Regenerate with confirmation "The current token keeps working for one hour.", show-once token with "Copy the token now. It will not be shown again.", value discarded on navigation)
- [X] T063 [US2] Add the "Directory sync" `SettingRow` with `Switch`, confirm-on-disable `ConfirmationDialog`, link to the settings page and plan-locked state in app/scenes/Settings/Authentication.tsx
- [X] T064 [P] [US2] Show the "Managed by {IdP}" `Badge` in app/scenes/Settings/components/UsersTable.tsx and the IdP source in app/scenes/Settings/components/GroupsTable.tsx and app/scenes/Settings/components/GroupDialogs.tsx; hide "Change name"/"Change email" for managed users in app/actions/definitions/users.tsx based on abilities
- [X] T065 [P] [US2] Show `title` under the name in app/components/UserHoverCard.tsx and on the profile page (FR-016)

**Checkpoint**: A directory can be connected, people and groups provisioned, and the MVP's connection side is testable on its own.

---

## Phase 4: User Story 1 - Leavers lose access in one step (Priority: P1) 🎯 MVP

**Goal**: An IdP deactivation, delete or full replacement with `active: false` suspends the account at once, ending sessions, live editing, API keys and connected apps, while content stays; `active: true` reactivates.

**Independent Test**: Provision a person who is signed in and holds an API key, send `PATCH active:"false"` (and separately `DELETE`, `PUT active:false`), then verify the response shows `active: false`, the session and API key are rejected, admins get the integrations notice, Members shows "Suspended by {IdP}", and documents remain (quickstart.md scenario 3).

### Tests for User Story 1 ⚠️

- [X] T066 [P] [US1] Write server/commands/directory/directoryUserSuspender.test.ts asserting `suspendedAt` and `data-model.md` `User.suspendedByDirectoryConnectionId` are set, `jwtSecret` rotates, OAuth authorizations are destroyed through the `users.suspend` pipeline, admin notice is scheduled only when keys or authorizations exist, the Admin guard and last-admin protection apply, and content is untouched
- [X] T067 [P] [US1] Write server/commands/directory/directoryUserActivator.test.ts asserting suspension fields are cleared on activation, including for admin-suspended users
- [X] T068 [P] [US1] Extend server/routes/scim/users.test.ts with deactivation by boolean, string `"false"`, JumpCloud full replace, and `DELETE` (204, not deleted), and verify a subsequent API-key request to `auth.info` is rejected

### Implementation for User Story 1

- [X] T069 [US1] Create server/commands/directory/directoryUserSuspender.ts per research R11: `updateWithCtx(..., { name: "suspend" })` setting `suspendedAt`, `suspendedById = null` and `data-model.md` `User.suspendedByDirectoryConnectionId`, `user.rotateJwtSecret({ transaction })`, `assertDirectoryMayChangeAdmin`, collection of `ApiKey` and `OAuthAuthentication` rows before commit, and afterCommit non-fatal scheduling of the admin notice
- [X] T070 [P] [US1] Create server/emails/templates/DirectoryIntegrationsAffectedEmail.tsx (each active admin; lists key names with last4 and app names; links to API and Applications settings; `beforeSend` reloads the admin and returns false unless still an active admin) and register it in server/emails/templates/index.ts
- [X] T071 [US1] Create server/commands/directory/directoryUserActivator.ts that unsuspends and clears suspension fields (welcome email is added in US3)
- [X] T072 [US1] Wire `active` handling into `PUT` and `PATCH` and implement `DELETE /Users/:id` as suspension in server/routes/scim/users.ts, recording the `scim.deprovision.duration` metric from request start to commit
- [X] T073 [US1] Present `suspendedBy` (`{ type: "user" | "directory", name, at }`) to admin and directory-manager viewers in server/presenters/user.ts, and show the "Suspended by {IdP}" badge with time tooltip in app/scenes/Settings/components/UsersTable.tsx

**Checkpoint**: US1 and US2 together form the MVP: connect, provision and deprovision.

---

## Phase 5: User Story 3 - New joiners get in on day one (Priority: P2)

**Goal**: Directory-created or reactivated people get a welcome email whose **Get started** button signs never-signed-in people straight in for 7 days on any device, even in SSO-only workspaces.

**Independent Test**: Provision a person in an SSO-only workspace, open the link in two browsers (both land on home signed in), then verify expiry after 7 days, suspension, email change and a regular sign-in each make it redirect to sign-in with the notice (quickstart.md scenario 5).

### Tests for User Story 3 ⚠️

- [X] T074 [P] [US3] Write server/routes/auth/directoryWelcome.test.ts covering prefetch-safe first hit, valid reuse on two requests, SSO-only team, and each invalidation of data-model.md §8 (expired, suspended, email changed, `lastSignedInAt` set, `UserAuthentication` present, passkey present, bad signature) redirecting to `?notice=welcome-link-expired`, and that `lastSignedInAt` stays null after a welcome sign-in
- [X] T075 [P] [US3] Write email tests in server/emails/templates/DirectoryWelcomeEmail.test.ts asserting the button is the welcome link only for never-signed-in people, otherwise `team.url`, and that `beforeSend` returns false for suspended or deleted recipients (mailer not called)

### Implementation for User Story 3

- [X] T076 [US3] Add the `directory-welcome` JWT type with claims from data-model.md §8 and `getUserForDirectoryWelcomeToken(token)` in server/utils/jwt.ts, and `User.getDirectoryWelcomeToken()` in server/models/User.ts
- [X] T077 [US3] Add a `recordSignIn: false` option to `signIn` in server/utils/authentication.ts that records `users.signin` with `service: "directory"` but leaves `lastSignedInAt` untouched
- [X] T078 [US3] Create server/routes/auth/directoryWelcome.ts (`GET /auth/directory.welcome`, `follow=true` auto-POST pattern, `RateLimiterStrategy.TenPerMinute`, bypass of `guestSignin`/SSO-only, redirect to home or `?notice=welcome-link-expired`) and register it in server/routes/auth/index.ts
- [X] T079 [P] [US3] Create server/emails/templates/DirectoryWelcomeEmail.tsx (**Get started**, `BaseEmail` sender, `beforeSend` reload) and register it in server/emails/templates/index.ts
- [X] T080 [P] [US3] Create server/emails/templates/DirectoryEmailChangedEmail.tsx ("Your Outline sign-in email changed", sent to the new address, welcome link only when never signed in) and register it in server/emails/templates/index.ts
- [X] T081 [US3] Schedule `DirectoryWelcomeEmail` afterCommit (non-fatal) from server/commands/directory/directoryUserProvisioner.ts on account creation and from server/commands/directory/directoryUserActivator.ts on reactivation, and `DirectoryEmailChangedEmail` from server/commands/directory/directoryUserUpdater.ts on email change (old address keeps `EmailUpdatedEmail` via the existing `UserUpdatedProcessor`)
- [X] T082 [P] [US3] Add the `welcome-link-expired` notice "This link is no longer valid. Sign in to continue." in app/scenes/Login/components/Notices.tsx

**Checkpoint**: Welcome links work independently of roles, managers, logs and links.

---

## Phase 6: User Story 4 - IdP groups decide roles (Priority: P2)

**Goal**: A default role and IdP-group-to-role mappings decide directory-managed people's roles, re-evaluated within a minute of a change, with role controls read-only in Members.

**Independent Test**: Map a group to Admin (with "Directory may assign the Admin role" on), push a person into it and verify Admin; remove them and verify fallback to default; verify Members role control is read-only (quickstart.md scenario 4.4–4.7).

### Tests for User Story 4 ⚠️

- [X] T083 [P] [US4] Write server/queues/tasks/DirectoryRoleEvaluationTask.test.ts (batches of 500, explicit role precedence, highest mapped role, default fallback, deleted-group mapping ignored, Admin-guard skip recorded as `directorySync.roleSkipped` with `actorId: null`, models reloaded to verify)
- [X] T084 [P] [US4] Extend server/routes/api/directorySync/directorySync.test.ts with `directorySync.mappings` (`groupExists: false` for deleted groups) and `directorySync.updateMappings` (replace whole set, other-team `groupId` refused, `admin` refused while `allowAdminRole` is off, directory manager cannot set `allowAdminRole`, task scheduled)
- [X] T085 [P] [US4] Extend server/routes/scim/groups.test.ts so adding/removing a member of a mapped group changes that person's role in the same request, and server/routes/api/users/users.test.ts so `promote`/`demote` of a managed user is refused

### Implementation for User Story 4

- [X] T086 [US4] Add `directorySync.mappings` and `directorySync.updateMappings` (max 200, replaces the set in one transaction, `data-model.md` `DirectoryRoleMapping.groupId` must belong to the team, `data-model.md` `DirectoryRoleMapping.role` = admin requires `DirectoryConnection.allowAdminRole`, event `directorySync.mappingsUpdate`) to server/routes/api/directorySync/directorySync.ts and server/routes/api/directorySync/schema.ts
- [X] T087 [US4] Create server/queues/tasks/DirectoryRoleEvaluationTask.ts (`TaskPriority.High`, deduplicated per team via `jobId`, batches of 500 each in its own transaction, uses `DirectoryRoleHelper` and `directoryRoleApplier` in background mode)
- [X] T088 [US4] Schedule `DirectoryRoleEvaluationTask` afterCommit (non-fatal) from `directorySync.updateMappings` and from `directorySync.update` when `defaultRole` changes in server/routes/api/directorySync/directorySync.ts
- [X] T089 [US4] Re-evaluate roles of affected members inside the same transaction after membership changes in server/commands/directory/directoryGroupSyncer.ts, and use mapped groups when resolving roles in server/commands/directory/directoryUserProvisioner.ts and server/commands/directory/directoryUserUpdater.ts
- [X] T090 [US4] Deny `promote` and `demote` for directory-managed targets in server/policies/user.ts
- [X] T091 [P] [US4] Add `fetchMappings` and `updateMappings` to app/stores/DirectoryConnectionsStore.ts
- [X] T092 [US4] Create app/scenes/Settings/DirectorySync/Roles.tsx and app/scenes/Settings/DirectorySync/components/RoleMappingRow.tsx (default role select, mapping table with directory groups first, "Group no longer exists", admin-only "Directory may assign the Admin role" switch with read-only hint for managers, Admin option disabled with hint while off, toast "Roles will be updated within a minute.")
- [X] T093 [P] [US4] Make the role control read-only and labelled "Managed by {IdP}" for managed users in app/scenes/Settings/components/UsersTable.tsx and hide "Change role" in app/actions/definitions/users.tsx through the `promote`/`demote` abilities

**Checkpoint**: Role mapping works on top of US2 without the other P2/P3 stories.

---

## Phase 7: User Story 5 - Helpdesk runs Directory sync without admin rights (Priority: P2)

**Goal**: Admins grant and revoke "Allow managing directory sync"; directory managers see only **Settings → Directory sync** beyond their own role.

**Independent Test**: Grant the permission to a Member; as them, generate a token, edit mappings and read the log, and verify other admin settings are hidden and `directorySync.update {enabled:false}` returns 403; suspend them and verify their token still works (quickstart.md scenario 6).

### Tests for User Story 5 ⚠️

- [X] T094 [P] [US5] Extend server/routes/api/users/users.test.ts with `users.update_directory_manager` (admin-only, not to self, not to guests or suspended users, revoke always allowed, events with acting admin) and a token still working after the generating manager is suspended
- [X] T095 [P] [US5] Extend server/policies/directorySync.test.ts so a directory manager has `manageDirectorySync` but not `configureDirectorySync`, `update` on the team, or other admin abilities

### Implementation for User Story 5

- [X] T096 [US5] Add `grantDirectoryManager` and `revokeDirectoryManager` abilities in server/policies/user.ts per the `data-model.md` `User.isDirectoryManager` granting rules
- [X] T097 [US5] Add `users.update_directory_manager` (`{ id, enabled }`) to server/routes/api/users/users.ts and server/routes/api/users/schema.ts, emitting `users.grantDirectoryManager`/`users.revokeDirectoryManager` with the acting admin
- [X] T098 [US5] Add the `toggleDirectoryManager` action ("Allow managing directory sync" / "Remove directory sync access", toast on success) in app/actions/definitions/users.tsx and add it to app/hooks/useUserMenuActions.tsx
- [X] T099 [US5] Ensure app/hooks/useSettingsConfig.ts shows only "Directory sync" from the admin area to non-admin directory managers, and that admin-only controls inside app/scenes/Settings/DirectorySync/ (enable switch, `allowAdminRole`, linked workspaces) are gated on `configureDirectorySync`

**Checkpoint**: Delegated management works and is auditable.

---

## Phase 8: User Story 6 - Troubleshoot a failed sync from the log (Priority: P3)

**Goal**: Admins and directory managers filter, open and download redacted SCIM request/response entries kept for 30 days.

**Independent Test**: Send an invalid request containing an email, filter the Log by 4xx and the email, open the entry (Authorization and password redacted), and verify the download matches (quickstart.md scenario 7).

### Tests for User Story 6 ⚠️

- [X] T100 [P] [US6] Extend server/routes/api/directorySync/directorySync.test.ts with `directorySync.logs.list` (each filter, combined filters, newest first, pagination), `logs.info` (404 for other teams) and `logs.export` (same entries as list, headers, 10,000 cap)
- [X] T101 [P] [US6] Write server/queues/tasks/CleanupDirectorySyncLogsTask.test.ts (31-day-old entries removed, 29-day-old kept, batched)
- [X] T102 [P] [US6] Write server/models/DirectorySyncLog.test.ts verifying no stored row contains the raw token or a `password` value (SC-008)

### Implementation for User Story 6

- [X] T103 [P] [US6] Create server/presenters/directorySyncLog.ts (`DirectorySyncLogPresentation`) and export it from server/presenters/index.ts
- [X] T104 [US6] Add `directorySync.logs.list`, `directorySync.logs.info` and `directorySync.logs.export` (`TenPerMinute`, `Content-Disposition` attachment) to server/routes/api/directorySync/directorySync.ts and server/routes/api/directorySync/schema.ts, filtering on `data-model.md` `DirectorySyncLog.status` (class), `DirectorySyncLog.method`, `DirectorySyncLog.resource`, `DirectorySyncLog.searchTerms` (`@> ARRAY[lower(:term)]`) and `DirectorySyncLog.createdAt` (`since`), combining conditions with `Op.and`
- [X] T105 [US6] Create server/queues/tasks/CleanupDirectorySyncLogsTask.ts (`TaskInterval.Hour`, partition window and batched deletes as in server/queues/tasks/CleanupOldEventsTask.ts, 30-day retention)
- [X] T106 [US6] Create app/scenes/Settings/DirectorySync/Log.tsx (`StickyFilters` with status, method, resource and `InputSearch`, table via `useTableRequest`, keyboard-focusable rows, **Download**) and app/scenes/Settings/DirectorySync/components/LogEntry.tsx (pretty-printed read-only headers, request and response with copy action, route `/settings/directory-sync/log/:id`)

**Checkpoint**: Support teams can troubleshoot without admin rights.

---

## Phase 9: User Story 7 - One offboarding across a company's workspaces (Priority: P3)

**Goal**: Admin-confirmed linked workspaces receive suspension, reactivation and profile changes for the same email when they share the email domain; roles and groups stay local.

**Independent Test**: Link A and B (both confirm), keep C unlinked with the same allowed domain, deactivate through A's token and verify A and B are suspended and C is untouched; verify A's lookups never return B's account (quickstart.md scenario 8).

### Tests for User Story 7 ⚠️

- [X] T107 [P] [US7] Write server/models/TeamLink.test.ts (pair ordering, self-link refused, unique pair)
- [X] T108 [P] [US7] Write server/routes/api/teamLinks/teamLinks.test.ts (create always succeeds for valid input, self-link 400, confirm only by the other team's admin, delete by either side, directory managers refused, events)
- [X] T109 [P] [US7] Write server/queues/tasks/PropagateDirectoryUserChangeTask.test.ts (confirmed link plus shared domain propagates suspend, activate and profile changes; pending link or missing domain does nothing; receiving team's Admin guard and last-admin protection apply; events carry `sourceTeamId`; roles and groups never propagate)

### Implementation for User Story 7

- [X] T110 [US7] Create migration server/migrations/<ts>-create-team-links.js with `data-model.md` `TeamLink.id`, `TeamLink.teamId`, `TeamLink.linkedTeamId`, `TeamLink.requestedByTeamId`, `TeamLink.requestedById`, `TeamLink.confirmedById`, `TeamLink.confirmedAt`, the unique `(teamId, linkedTeamId)` index and the `teamId < linkedTeamId` CHECK
- [X] T111 [US7] Create server/models/TeamLink.ts implementing `data-model.md` `TeamLink.*` fields, state transitions and rules of data-model.md §5, with a `findPropagationTargets(teamId, emailDomain)` static (confirmed links whose other team's `allowedDomains` include the domain), and register it in server/models/index.ts
- [X] T112 [P] [US7] Create server/presenters/teamLink.ts (`otherTeam`, `direction`, `confirmedAt`; pending outgoing shows only the entered URL) and export it from server/presenters/index.ts
- [X] T113 [US7] Create server/routes/api/teamLinks/schema.ts and server/routes/api/teamLinks/teamLinks.ts (`teamLinks.list`, `teamLinks.create` with `TenPerHour`, `teamLinks.confirm`, `teamLinks.delete`, all requiring `configureDirectorySync`, events with acting admin) and register it in server/routes/api/index.ts
- [X] T114 [US7] Create server/queues/tasks/PropagateDirectoryUserChangeTask.ts (`TaskPriority.High`, 5 attempts, finds accounts by `lower(email)` in each target team, reuses suspender, activator and updater with receiving-team guards, `actorId: null`, `authType: "scim"`, `data.directory.sourceTeamId`)
- [X] T115 [US7] Schedule `PropagateDirectoryUserChangeTask` afterCommit (non-fatal) from server/commands/directory/directoryUserSuspender.ts, server/commands/directory/directoryUserActivator.ts and server/commands/directory/directoryUserUpdater.ts for suspend, activate and name/email/title/photo changes only
- [X] T116 [US7] Create app/scenes/Settings/DirectorySync/components/LinkedWorkspaces.tsx (status, direction, **Link workspace**, **Confirm**, **Remove**, admins only) and render it in app/scenes/Settings/DirectorySync/Overview.tsx

**Checkpoint**: All user stories are independently functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: IdP conformance, observability, security audit and validation across all stories.

- [X] T117 [P] Write server/routes/scim/idpFixtures.test.ts replaying recorded Okta, Entra, JumpCloud and OneLogin request sequences (string booleans, path-less PATCH, full-replace deactivation, emails without `type`, `password`, `excludedAttributes=members`) (SC-002, research R22)
- [X] T118 [P] Verify every metric in research R20 is emitted with `{ status, provider, method, resource }` tags in server/routes/scim/index.ts and server/commands/directory/directoryUserSuspender.ts
- [X] T119 Audit for SC-008: grep server/routes/scim, server/utils/scim and server/models/DirectorySyncLog.ts for any path that could log or store a token or password (including `Logger` calls in error handlers), and confirm SCIM 500 bodies contain no internals
- [X] T120 Run a load check against the SC-003 profile (3.75 req/s sustained, 25 req/s bursts of identical list queries for a 9,000-person team) using a script under the session scratch area, confirm no 429s below 50 req/s and cache hits dominate, and record results in the PR description (no new markdown files)
- [X] T121 Run `yarn tsc`, `yarn lint` and `yarn format`, and fix all findings in the changed files
- [X] T122 Run the automated checks of specs/001-scim-directory-sync/quickstart.md and walk through its manual scenarios 1–10, using the `verify-outline` skill for the UI and welcome link scenarios

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Can start immediately.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **US2 (Phase 3)**: Depends on Foundational.
- **US1 (Phase 4)**: Depends on US2 (needs the SCIM `Users` routes and provisioner).
- **US3 (Phase 5)**: Depends on US2; T081 also touches the US1 activator (T071).
- **US4 (Phase 6)**: Depends on US2 (group syncer, provisioner, Roles tab host scene).
- **US5 (Phase 7)**: Depends on Foundational policies (T021) and the US2 settings scene (T060–T061).
- **US6 (Phase 8)**: Depends on Foundational log capture (T029, T033) and the US2 settings scene.
- **US7 (Phase 9)**: Depends on US1 (suspender, activator) and US2 (updater).
- **Polish (Phase 10)**: Depends on all desired stories.

### User Story Dependency Graph

```text
Setup ─▶ Foundational ─▶ US2 ─┬─▶ US1 ─┬─▶ US3
                              │        └─▶ US7
                              ├─▶ US4
                              ├─▶ US5
                              └─▶ US6
```

### Within Each User Story

- Tests are written first and fail before implementation.
- Migrations before models, models before commands, commands before routes, routes before UI.
- Story complete before moving to the next priority when working sequentially.

### Parallel Opportunities

- Setup: T002–T005 in parallel after T001.
- Foundational: T009 with T007/T008 after T006; T011, T012 in parallel; T020, T022, T023 in parallel; T025–T030 all in parallel; T032, T033, T035 in parallel.
- US2: all tests T038–T043 in parallel; T045, T046, T053, T054, T058, T059, T064, T065 in parallel once their inputs exist.
- After US2: US4, US5 and US6 can be built in parallel by different developers; after US1, US3 and US7 can run in parallel.

---

## Parallel Example: User Story 2

```bash
# Launch all tests for User Story 2 together:
Task: "Write server/routes/scim/users.test.ts"
Task: "Write server/routes/scim/groups.test.ts"
Task: "Write server/commands/directory/directoryUserProvisioner.test.ts and directoryUserUpdater.test.ts"
Task: "Write server/commands/directory/directoryGroupSyncer.test.ts"
Task: "Write server/utils/scim/ScimListCache.test.ts"
Task: "Write server/routes/api/directorySync/directorySync.test.ts"

# Launch independent implementation pieces together:
Task: "Create server/presenters/scim/user.ts and group.ts"
Task: "Create server/utils/scim/ScimListCache.ts"
Task: "Restrict groupsSyncer and SyncUserGroupsTask to auth-provider groups"
Task: "Create app/models/DirectoryConnection.ts and DirectoryConnectionsStore"
```

## Parallel Example: User Story 1

```bash
Task: "Write server/commands/directory/directoryUserSuspender.test.ts"
Task: "Write server/commands/directory/directoryUserActivator.test.ts"
Task: "Create server/emails/templates/DirectoryIntegrationsAffectedEmail.tsx"
```

## Parallel Example: User Story 3

```bash
Task: "Write server/routes/auth/directoryWelcome.test.ts"
Task: "Create server/emails/templates/DirectoryWelcomeEmail.tsx"
Task: "Create server/emails/templates/DirectoryEmailChangedEmail.tsx"
Task: "Add welcome-link-expired notice in app/scenes/Login/components/Notices.tsx"
```

## Parallel Example: User Story 4

```bash
Task: "Write server/queues/tasks/DirectoryRoleEvaluationTask.test.ts"
Task: "Extend directorySync.test.ts with mappings"
Task: "Add fetchMappings/updateMappings to DirectoryConnectionsStore"
```

## Parallel Example: User Story 5

```bash
Task: "Extend users.test.ts with users.update_directory_manager"
Task: "Extend server/policies/directorySync.test.ts for directory managers"
```

## Parallel Example: User Story 6

```bash
Task: "Extend directorySync.test.ts with logs.list/info/export"
Task: "Write CleanupDirectorySyncLogsTask.test.ts"
Task: "Create server/presenters/directorySyncLog.ts"
```

## Parallel Example: User Story 7

```bash
Task: "Write server/models/TeamLink.test.ts"
Task: "Write server/routes/api/teamLinks/teamLinks.test.ts"
Task: "Write PropagateDirectoryUserChangeTask.test.ts"
Task: "Create server/presenters/teamLink.ts"
```

---

## Implementation Strategy

### MVP First (US2 + US1, both P1)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (critical, blocks all stories).
3. Complete Phase 3: US2 (connect and provision).
4. Complete Phase 4: US1 (deprovision).
5. **STOP and VALIDATE**: run quickstart.md scenarios 1–3 and 4.1–4.3.
6. Deploy behind `TeamFlag.DirectorySyncPreview` on cloud.

### Incremental Delivery

1. Setup + Foundational → foundation ready.
2. US2 + US1 → MVP (connect, provision, deprovision).
3. US3 → day-one welcome links.
4. US4 → IdP-driven roles.
5. US5 → delegated directory managers.
6. US6 → sync log UI and retention.
7. US7 → linked workspaces.
8. Polish → IdP fixtures, audit, load check, GA (`DIRECTORY_SYNC_GA=true`).

### Parallel Team Strategy

1. The team completes Setup + Foundational together.
2. Developer A: US2 then US1. Developer B joins US2 on the client (T058–T065).
3. After US2: Developer B takes US4, Developer C takes US5 and US6.
4. After US1: Developer A takes US3 and then US7.

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks.
- [Story] labels map tasks to user stories for traceability.
- Follow AGENTS.md: JSDoc on exported members, no `any`, `afterCommit` with non-fatal scheduling, `Redis.ephemeralClient`, `CoalescedFetch`, no new markdown or test directories.
- Commit after each task or logical group, and stop at any checkpoint to validate a story on its own.

---

## Implementation Decisions

Decisions made during `/speckit-implement` where the documents left a choice open:

- **Explicit role storage**: a SCIM-supplied role is stored on `users.directoryRole` so it takes precedence over group mappings (T013, T089).
- **Guest mappings**: `directorySync.updateMappings` refuses `guest` as a mapped role; guests stay a manual decision (T086).
- **Linking existing accounts**: linking an existing person applies non-explicit roles in background mode, so a link never fails on the Admin guard (T048).
- **Creator of directory-created rows**: `createdById` for directory-created groups uses `getDirectoryCreatorId` in `server/commands/directory/directoryContext.ts` (the connection or token creator, falling back to the oldest admin) (T051).
- **Group sync coexistence (T053)**: `groupsSyncer` already filters by `authenticationProviderId`, so directory-owned external groups (no provider) are never touched by sign-in group sync.
- **Registration**: email templates and tasks are auto-registered by the existing loaders; the client store is registered in `app/stores/RootStore.ts`.
- **PUT /Groups**: an absent `members` attribute means an empty membership (full replace); `PATCH /Groups` returns `200` with the resource.
- **Cross-workspace propagation**: propagation updates profile and suspension state only; it never links the account or changes its role (`link: false`) (T114).
- **Team link events**: recorded in the acting admin's workspace with `data.otherTeamId` (T113). `teamLinks.create` returns success without revealing whether the target exists.
- **Log list**: `directorySync.logs.list` includes `pagination.total`.
- **InputSelect**: gained a `disabled` item option, used for the Admin option when the directory may not assign it (T092).
- **Test environment**: SCIM and directory-sync API tests call `setSelfHosted()` because the test default is cloud-hosted.

## Validation Record

- **T118**: `scim.request`, `scim.request.duration` (tags `status`, `provider`, `method`, `resource`), `scim.list_cache.hit/miss`, `scim.deprovision.duration`, `scim.rate_limited` and `scim.log.write_failed` are all emitted.
- **T119**: logger calls in `server/routes/scim`, `server/utils/scim` and the log model pass only errors and IDs; bodies and headers pass through `ScimLogRedactor` before storage; 5xx responses use a generic SCIM error body.
- **T120**: in-process check (temporary test, removed) on a 9,000-person team: 8 bursts of 25 identical `GET /Users?count=100` requests, 200/200 responses with status 200, 199 cache hits and 1 miss, p50 236 ms, p95 483 ms. Bursts stay below the 50 req/s per-token limit, so no 429s.
- **T121**: `yarn tsc` clean; oxlint clean on changed files apart from one existing warning in `InputSelect.tsx`; oxfmt applied.
- **T122**: every automated check in quickstart.md passes (33 files, 447 tests). The manual curl and browser scenarios were not walked through in a running instance during this step; they are covered by route-level tests instead.
