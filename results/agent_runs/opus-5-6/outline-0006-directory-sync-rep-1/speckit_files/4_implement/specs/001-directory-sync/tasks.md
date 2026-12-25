---

description: "Task list for Directory Sync (SCIM 2.0 provisioning)"
---

# Tasks: Directory Sync (SCIM 2.0 provisioning)

**Input**: Design documents from `/specs/001-directory-sync/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. The spec sets measurable isolation and security test outcomes (SC-007, SC-008), and the plan's test strategy and gates require tests for critical paths next to the code.

**Organization**: Tasks are grouped by user story so each story can be built, tested and demonstrated as an increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other [P] tasks around it (different files, no dependency on an unfinished task)
- **[Story]**: The user story the task belongs to (US1 to US8)
- R1 to R13 and F1 to F15 refer to sections of research.md. FR and SC numbers refer to spec.md
- "Per data-model.md: `Entity.field`" means that document is the source of the field's type, nullability, uniqueness and allowed values. Those rules are not repeated here

## Path Conventions

- Existing monorepo: `server/`, `app/`, `shared/`, `plugins/` at the repository root
- Tests are collocated as `*.test.ts`. No new test directories. A server test that uses `vi.mock` or `vi.resetModules` starts with `// @vitest-isolate true`
- Tasks, processors and email templates are registered automatically from their directories. Models, policies, presenters and API routes need an entry in the matching `index.ts`
- Do not add translation strings by hand. Do not create Markdown files outside `specs/`

---

## Phase 1: Setup

**Purpose**: Confirm the assumptions the design rests on, and add configuration.

- [X] T001 Install dependencies with `yarn install` using a Node version allowed by `engines` in `package.json`, start Postgres and Redis, and confirm `yarn tsc`, `yarn lint` and `yarn test server/models/User.test.ts` pass before any change
- [X] T002 [P] Verify that `commit()` waits for asynchronous `afterCommit` callbacks, including one registered inside a savepoint, by adding a case to `server/storage/transaction.test.ts`. R4 depends on this; if it fails, stop and revise R4 before Phase 3
- [X] T003 [P] Add `SCIM_ENABLED` (default true) and `SCIM_GENERAL_AVAILABILITY` (default false) to `server/env.ts` with JSDoc, and document both in `.env.sample`
- [X] T004 [P] Add `PlanFeature.DirectorySync` in `shared/types/plans.ts` and extend `shared/utils/PlanHelper.test.ts` to show that Business and Enterprise include it and Standard and Community do not
- [X] T005 [P] Add `AuthenticationType.SCIM = "scim"` in `shared/types/auth.ts`; create `shared/types/directory.ts` with `DirectoryProvider` plus enums for alert kinds, link end reasons, propagation status, welcome link kinds, and handover kinds and statuses, using the values in data-model.md; export it from `shared/types/index.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, shared models, the directory as an actor, and an authenticated, limited, logged SCIM app with no resources yet.

**⚠️ CRITICAL**: No user story can start before this phase is complete. Log recording, redaction and 30-day cleanup are here on purpose: no IdP may connect before they work.

### Schema and models

- [X] T006 Create the migration `server/migrations/<timestamp>-create-directory-sync.js` with all 10 new tables, the new columns on `users`, `external_groups` and `events`, and every constraint, unique index and log index in data-model.md. Include the "exactly one source" check and partial unique index on `external_groups`. Use nullable columns or constant defaults only, and provide a working `down`
- [X] T007 Create a second migration `server/migrations/<timestamp>-add-directory-sync-user-indexes.js` that builds the two `users` indexes in data-model.md with `CREATE INDEX CONCURRENTLY IF NOT EXISTS`, outside a transaction. Run `yarn db:migrate`, roll both migrations back, and migrate again to verify
- [X] T008 [P] Create `server/models/DirectoryConnection.ts` with token helpers (generate `ol_scim_` plus `randomString(40)`, hash, find by hash, rotate, end previous, confirm, clear), following R3: rotation copies the current token's confirmation to the previous token, and a second rotation within the hour drops the oldest. Per data-model.md: `DirectoryConnection.teamId`, `DirectoryConnection.enabled`, `DirectoryConnection.provider`, `DirectoryConnection.createdById`, `DirectoryConnection.tokenHash`, `DirectoryConnection.tokenLast4`, `DirectoryConnection.tokenCreatedAt`, `DirectoryConnection.tokenCreatedById`, `DirectoryConnection.tokenConfirmedAt`, `DirectoryConnection.tokenConfirmedById`, `DirectoryConnection.previousTokenHash`, `DirectoryConnection.previousTokenExpiresAt`, `DirectoryConnection.previousTokenConfirmedAt`, `DirectoryConnection.defaultRole`, `DirectoryConnection.rolesRevision`, `DirectoryConnection.version`, `DirectoryConnection.lastRequestAt`. Skip the hashes and `version` in changesets
- [X] T009 [P] Create `server/models/DirectoryUser.ts`. Per data-model.md: `DirectoryUser.userId`, `DirectoryUser.teamId`, `DirectoryUser.directoryConnectionId`, `DirectoryUser.externalId`, `DirectoryUser.role`, `DirectoryUser.active`, `DirectoryUser.photoUrl`, `DirectoryUser.removedAt`
- [X] T010 [P] Create `server/models/DirectoryGroupUser.ts` (composite primary key) and `server/models/DirectoryRoleMapping.ts` (validate that the external group belongs to the same connection). Per data-model.md: `DirectoryGroupUser.externalGroupId`, `DirectoryGroupUser.userId`, `DirectoryRoleMapping.directoryConnectionId`, `DirectoryRoleMapping.externalGroupId`, `DirectoryRoleMapping.role`, `DirectoryRoleMapping.createdById`
- [X] T011 [P] Create `server/models/DirectoryAlert.ts` with `raise` (does nothing if the same alert is open) and `resolve` helpers. Per data-model.md: `DirectoryAlert.teamId`, `DirectoryAlert.directoryConnectionId`, `DirectoryAlert.kind`, `DirectoryAlert.userId`, `DirectoryAlert.data`, `DirectoryAlert.resolvedAt`
- [X] T012 [P] Create `server/models/DirectorySyncLog.ts` without `updatedAt`, storing headers and bodies as text (R12). Per data-model.md: `DirectorySyncLog.directoryConnectionId`, `DirectorySyncLog.teamId`, `DirectorySyncLog.method`, `DirectorySyncLog.path`, `DirectorySyncLog.query`, `DirectorySyncLog.status`, `DirectorySyncLog.durationMs`, `DirectorySyncLog.requestHeaders`, `DirectorySyncLog.requestBody`, `DirectorySyncLog.responseBody`, `DirectorySyncLog.requestBodySize`, `DirectorySyncLog.error`, `DirectorySyncLog.resourceType`, `DirectorySyncLog.resourceId`, `DirectorySyncLog.subjectEmail`, `DirectorySyncLog.subjectExternalId`, `DirectorySyncLog.notes`
- [X] T013 Update the existing models: add columns and associations in `server/models/User.ts` per data-model.md: `User.title`, `User.directoryConnectionId`, `User.suspendedByConnectionId`, `User.canManageDirectorySync`; in `server/models/ExternalGroup.ts` per data-model.md: `ExternalGroup.authenticationProviderId`, `ExternalGroup.directoryConnectionId`; in `server/models/Event.ts` per data-model.md: `Event.directoryConnectionId`; add `TeamFlag.DirectorySync` in `server/models/Team.ts`. Fix any type errors caused by the now nullable `authenticationProviderId`
- [X] T014 Export the new models from `server/models/index.ts` and add factories `buildDirectoryConnection` (returning the plain token), `buildDirectoryUser` and `buildDirectoryGroup` to `server/test/factories.ts` (depends on T008 to T013)

### Directory as the actor

- [X] T015 Allow `directoryConnection` in place of `user` in the authentication and hook context types in `server/types.ts` and `server/context.ts`, accept it in `createContext`, carry it through `withTransaction` and `toHookContext`, and make `actorId` nullable in `BaseEvent`. Existing callers that require `ctx.auth.user` must still type-check without assertions
- [X] T016 In `server/models/base/Model.ts` (`insertEvent`) and `Event.createFromContext` in `server/models/Event.ts`, record `directoryConnectionId`, leave `actorId` null for directory changes (also on user create, where it falls back to the new user today), and take the team from the connection when the model has none (F10). Add tests to `server/models/base/Model.test.ts`, including a `GroupUser` event
- [X] T017 Review every use of `actorId` in `server/queues/processors/`, `server/queues/tasks/` and `plugins/webhooks/server/`, and make each safe when it is null. Cover webhook delivery of a directory event with `actorId: null` in `plugins/webhooks/server/tasks/DeliverWebhookTask.test.ts`
- [X] T018 [P] Return directory events from `events.list` and present them with `actor: null` and a `directory` label, in `server/routes/api/events/events.ts` and `server/presenters/event.ts`, as specified in contracts/management-api.md. Events with neither an actor nor a connection stay hidden. Add tests in `server/routes/api/events/events.test.ts` (F9)
- [X] T019 [P] Add all audit event names listed in contracts/management-api.md to `EventHelper.AUDIT_EVENTS` in `shared/utils/EventHelper.ts`, and add the matching event types in `server/types.ts`

### Availability and permissions

- [X] T020 Create `server/models/helpers/DirectorySyncHelper.ts` with `isAvailable(team)` exactly as in R2, `providerName(provider)`, and `bumpVersion(connectionId)`, which increments `DirectoryConnection.version` in its own statement and returns the current `rolesRevision`. Test all availability combinations in `server/models/helpers/DirectorySyncHelper.test.ts`
- [X] T021 Create `server/policies/directoryConnection.ts` with `manageDirectorySync` and `administerDirectorySync` on Team, both admin-only for now and false when the feature is unavailable. Register it in `server/policies/index.ts` and test it in `server/policies/directoryConnection.test.ts`

### SCIM app

- [X] T022 [P] Create SCIM error constructors and `server/routes/scim/middlewares/scimErrorHandler.ts`, mapping every row of the error table in contracts/scim-api.md. Unknown errors return no internal details, and timeouts and database outages return 503
- [X] T023 [P] Create `server/routes/scim/utils/DirectoryLogRedactor.ts` implementing the five redaction rules in R12. Keep names and mark values as redacted. Test with a fixed set of secrets in headers, nested and URN-prefixed body keys, PATCH paths, no-path PATCH values, filters, error text and response bodies, in `server/routes/scim/utils/DirectoryLogRedactor.test.ts`
- [X] T024 Create `server/routes/scim/middlewares/scimAuth.ts` following R3: read only the `Authorization` header, load the connection and team by current or unexpired previous hash, and record on the context which token was used and whether it is confirmed. Return one identical 401 for every failure, including sync off, feature unavailable and a suspended team. Update `lastRequestAt` at most once a minute
- [X] T025 Create `server/routes/scim/middlewares/scimRateLimiter.ts`: 300 requests per 5 seconds per connection, and 20 failed tokens per minute per IP counted only after a failure. Use `Redis.ephemeralClient`, ignore `RATE_LIMITER_MULTIPLIER`, and return 429 with `Retry-After`. A valid token must keep working from an IP that is blocked for invalid ones
- [X] T026 Create `server/routes/scim/middlewares/scimLogger.ts` and `server/queues/tasks/WriteDirectorySyncLogTask.ts`: on the response `finish` event, redact and insert one entry without delaying the response. If the insert fails, queue the redacted entry. Bodies that cannot be parsed or are too large store size and error only. Wait for writes in progress through `ShutdownHelper`, and expose a way for routes to add notes and the subject's email and external id
- [X] T027 [P] Create `server/queues/tasks/CleanupDirectorySyncLogsTask.ts`: hourly, 15 partitions, batches of 1,000, deleting entries older than 30 days. Test the boundary in `server/queues/tasks/CleanupDirectorySyncLogsTask.test.ts`
- [X] T028 [P] Add `timing()` to `server/logging/Metrics.ts`
- [X] T029 Create the Koa app in `server/routes/scim/index.ts`, ordered as error handler, authentication, logger, rate limiter, body parser (so 429, 413 and invalid JSON are logged, and unauthenticated bodies are not read), then a SCIM 404. Accept the content types in contracts/scim-api.md with a 5 MB limit enforced while reading; first check that `koa-body` parses `application/scim+json`. Reply with `application/scim+json`, emit request count and duration metrics tagged by status class, method, resource and provider (FR-057), and return 404 for every path when `SCIM_ENABLED` is false
- [X] T030 Mount the app at `/scim/v2` in `server/services/web.ts` next to `/api`, before `attachCSRFToken` and `csp` (depends on T029)
- [X] T031 [P] Implement `/ServiceProviderConfig`, `/ResourceTypes` and `/Schemas`, each with its by-id form, in `server/routes/scim/discovery.ts`, describing only what contracts/scim-api.md supports
- [X] T032 Test the app in `server/routes/scim/index.test.ts`: other Outline credentials are refused on SCIM, SCIM tokens are refused on `/api`, `/mcp`, `/oauth` and collaboration, all 401 bodies are identical, both rate limits, wrong content type, oversized and broken bodies, one log entry per authenticated request including 4xx and 429, and no secret in any stored column (depends on T022 to T031)

**Checkpoint**: A valid token gets discovery responses, every request is logged without credentials, and entries are cleaned up.

---

## Phase 3: User Story 1 - Connect a directory and provision joiners (Priority: P1) 🎯 MVP

**Goal**: An admin turns Directory Sync on, generates a token, and the IdP creates or matches people.

**Independent Test**: Connect a test IdP, assign one new person and one who already has an account. One account is created, the other is matched, and there are no duplicates.

### Tests for User Story 1

> Write these first and confirm they fail.

- [X] T033 [P] [US1] Contract tests for list, read, create, replace and modify of Users in `server/routes/scim/users.test.ts`: the create table for active accounts, all filters, paging, `attributes` and `excludedAttributes`, IdP behavior in R13, unknown attributes, a discarded `password`, uniqueness and invalid-value errors, and repeated requests
- [X] T034 [P] [US1] Isolation tests in `server/routes/scim/isolation.test.ts`: a second workspace, and one with the same allowed domain but no link, for every endpoint, with identical queries sent back to back. Unknown and foreign ids must give identical responses. Later stories add their endpoints here
- [X] T035 [P] [US1] API tests in `server/routes/api/directorySync/directorySync.test.ts` for the endpoints in T053: roles, refusal of API keys, token shown once, hashes never returned, rotation, early end, and turning off and on
- [X] T036 [P] [US1] Protection tests in `server/models/User.test.ts` and `server/routes/api/users/users.test.ts`: a table of every existing route and command that can change name, email, title, photo or role, including API keys, email change confirmation and SSO sign-in

### People

- [X] T037 [P] [US1] Implement the strict filter parser in `server/routes/scim/utils/ScimFilter.ts` with `ScimFilter.test.ts`, accepting only the filters in contracts/scim-api.md and returning `invalidFilter` for everything else
- [X] T038 [P] [US1] Implement user PATCH parsing in `server/routes/scim/utils/ScimPatch.ts` with `ScimPatch.test.ts`: `op` in any case, no path, dotted and URN keys, value filters, up to 1,000 operations, ignored unknown attributes, `invalidPath` and `noTarget`
- [X] T039 [P] [US1] Create Zod schemas and attribute normalization in `server/routes/scim/schema.ts` following R13 (string `active`, choice of email and name, `userName` equal to the primary email). Per the validation rules in data-model.md: `User.email`, `User.name`, `User.title`, `DirectoryUser.photoUrl`, `DirectoryUser.role`
- [X] T040 [US1] Add the protection hook to `server/models/User.ts` as described under Model hooks in data-model.md, with a clear "Managed by" error and the exception for the role in a linked workspace. Change `isInvited` and the `invited` scope to exclude directory-managed people. In `BeforeDestroy`, delete the `directory_users` row in the same transaction
- [X] T041 [US1] Align the other definitions of "invited" with T040: `getCounts` in `server/models/User.ts`, `server/models/helpers/Filters.ts`, `server/mcp/tools/users.ts` and `app/models/User.ts`. In `server/queues/tasks/InviteReminderTask.ts` also skip anyone with a `directory_users` row, so turning sync off sends no invite reminders
- [X] T042 [US1] Add hooks that call `DirectorySyncHelper.bumpVersion` through `afterCommit`, once per transaction and connection, when a SCIM-visible field changes, in `server/models/User.ts` and `server/models/DirectoryUser.ts` (R4). Accounts not yet matched also count, as lists include them
- [X] T043 [US1] Create `server/models/helpers/DirectoryRoleHelper.ts` with `resolve` returning the explicit role, else the default (T074 adds mappings), and `apply`, which keeps the last active admin's role and raises `last_admin_demotion`. An explicit Guest without `PlanFeature.Guests` is `invalidValue`. Skip the workspace-domain rule for guests (R6)
- [X] T044 [US1] Create `server/commands/directoryUserProvisioner.ts` with `directoryUserProvisioner.test.ts`: create, match by exact case-insensitive email, adopt by id, replace and modify, following the lock order in data-model.md and the email lock `users:email:{teamId}`. Store emails in lowercase, ignore invite-only and allowed-domain settings (FR-021), and emit `users.create`, `users.update`, `users.promote` and `users.demote` with the directory context. After commit, evaluate a person again if `rolesRevision` changed. Until T064, refuse `active: false` with a clear error; never accept it without effect
- [X] T045 [US1] Import photos in `server/queues/tasks/UploadUserAvatarTask.ts` with the directory context, scheduled after commit. Do nothing if the person's stored `photoUrl` has changed since; a failed download keeps the current avatar, and clearing the photo clears the avatar
- [X] T046 [US1] Update `server/commands/userProvisioner.ts`: do not overwrite protected fields for directory-managed people (F7), and take the email lock and check again before creating. The create branch opens a transaction without passing it to `createWithCtx`; pass it, or the lock has no effect. Take the same lock in `server/commands/userInviter.ts`. Test SCIM and SSO creating one email at the same time, with separate transactions, in `server/commands/userProvisioner.test.ts`
- [X] T047 [US1] Skip `WelcomeEmail` in `server/queues/processors/UserCreatedProcessor.ts` for anyone with a `directory_users` row, for `users.create` as well as `users.invite_accepted` (F8; with T040 they no longer count as invited). Update `server/queues/processors/UserCreatedProcessor.test.ts`

### SCIM Users endpoints

- [X] T048 [P] [US1] Create `server/presenters/scimUser.ts`, matching the User example in contracts/scim-api.md and applying `attributes` and `excludedAttributes`. Report `active` from the account's suspension
- [X] T049 [P] [US1] Implement `server/routes/scim/utils/ScimListCache.ts` as in R4: key by connection, version and query, keep for at most 10 minutes in `Redis.ephemeralClient`, compute the answer when Redis fails, and report the hit rate (FR-057). Test in `ScimListCache.test.ts` that two connections with identical queries never share an answer
- [X] T050 [US1] Implement list, read, create, replace and modify in `server/routes/scim/users.ts` in one transaction per write, always incrementing the version even when nothing changed, and register the routes in `server/routes/scim/index.ts`. Use only the primary database. Make T033 and T034 pass
- [X] T051 [US1] Add read-after-write tests to `server/routes/scim/users.test.ts`: change a name through SCIM, through the Outline API, and by deleting an account, and check that an earlier cached list is not served

### Connection management

- [X] T052 [US1] Create `server/commands/directoryDisabler.ts` with `directoryDisabler.test.ts`: in one transaction clear both tokens and `directoryConnectionId` on accounts, set `enabled` to false, and leave suspensions and `directory_users` unchanged. Lock out changes in progress by locking the connection row
- [X] T053 [US1] Create the routes `.info`, `.enable`, `.disable`, `.update` (provider only), `.generateToken`, `.expirePreviousToken` and `.overview` in `server/routes/api/directorySync/`, with schemas, `server/presenters/directoryConnection.ts`, `AuthenticationType.APP`, and audit events. Register them in `server/routes/api/index.ts`. Admin-generated tokens are confirmed at once. Overview counts follow FR-007. Make T035 pass
- [X] T054 [US1] Create `server/queues/tasks/DisableIneligibleDirectoriesTask.ts` (hourly, runs the normal turn-off) and trigger it from `server/queues/processors/TeamUpdatedProcessor.ts`. Test a downgrade in `server/queues/tasks/DisableIneligibleDirectoriesTask.test.ts`

### Interface

- [X] T055 [P] [US1] Create `app/models/DirectoryConnection.ts` and `app/stores/DirectoryConnectionStore.ts` using `CoalescedFetch`, and register the store in `app/stores/RootStore.ts`. Keep a new token only in component state, never in the store
- [X] T056 [P] [US1] Return `title` to everyone from `server/presenters/user.ts`, add it to `app/models/User.ts`, and show it in `app/components/UserHoverCard.tsx` and `app/scenes/Settings/Profile.tsx` (FR-019)
- [X] T057 [US1] Add the **Directory sync** row with a switch to `app/scenes/Settings/Authentication.tsx`, hidden when unavailable. Turning off asks for confirmation and lists the effects
- [X] T058 [US1] Create the page shell with tabs in `app/scenes/Settings/DirectorySync/index.tsx`, plus `Overview.tsx` and `Setup.tsx`: IdP choice with matching help, base URL and token with **Copy**, rotation, **End now** for the previous token, and before the first token the warning that directory rules may change existing roles, including admins. Add the page to `app/hooks/useSettingsConfig.ts` (including its `useComputed` dependencies) and any tab routes to `app/routes/settings.tsx`

**Checkpoint**: Quickstart scenario 1 passes. An IdP can connect and create, match, read and update people.

---

## Phase 4: User Story 2 - Remove a leaver in one step (Priority: P1)

**Goal**: Deactivating someone in the IdP ends every form of access within 60 seconds, and their content stays.

**Independent Test**: Sign a person in on two devices, create an API key and authorize an app, then deactivate them from the IdP. All access is refused within 60 seconds and their documents remain.

### Tests for User Story 2

- [X] T059 [P] [US2] Leaver access tests in `server/commands/directoryUserSuspender.test.ts`: sessions, collaboration tokens, API keys, access and refresh tokens, authorization codes, emailed sign-in tokens and codes; then again after reactivation, when old sessions must stay ended and keys must work
- [X] T060 [P] [US2] Extend `server/routes/scim/users.test.ts` with deactivation, DELETE, 404 after delete, re-creation, every row of the suspension ownership table in R5, the create rows for suspended accounts, and the last admin (400 `mutability`, log entry, alert). Test two last admins deactivated at the same time with separate transactions

### Implementation for User Story 2

- [X] T061 [US2] Create `server/models/DirectoryHandover.ts` with a factory, and export it. Per data-model.md: `DirectoryHandover.teamId`, `DirectoryHandover.userId`, `DirectoryHandover.kind`, `DirectoryHandover.apiKeyId`, `DirectoryHandover.oauthClientId`, `DirectoryHandover.name`, `DirectoryHandover.lastActiveAt`, `DirectoryHandover.expiresAt`, `DirectoryHandover.status`, `DirectoryHandover.assignedToId`, `DirectoryHandover.assignedById`, `DirectoryHandover.assignedAt`, `DirectoryHandover.completedAt`, `DirectoryHandover.lastNotifiedAt`
- [X] T062 [US2] Create `server/commands/directoryUserSuspender.ts` with suspend and reactivate. Suspending does everything R8 lists in one transaction (welcome links are added in T108), then after commit deletes the pending email code and calls `AuthenticationExtension.invalidate` directly. Reactivating applies the ownership rules in R5, restores open handover items and re-evaluates the role. Report the time from request to suspension (FR-057)
- [X] T063 [US2] Refuse the last admin's deactivation in `server/commands/directoryUserSuspender.ts`, raising `last_admin_deactivation` in a separate transaction because the request's own is rolled back. Resolve last-admin alerts, and re-evaluate the kept admin's role, when a new or reactivated admin appears (R6 and the alert table in data-model.md)
- [X] T064 [US2] Support `active` in create, PUT and PATCH, and implement DELETE, in `server/routes/scim/users.ts` and `server/commands/directoryUserProvisioner.ts`, removing the refusal added in T044. Accounts with `removedAt` return 404 and are left out of lists until a create re-matches them. Make T059 and T060 pass
- [X] T065 [P] [US2] Return false for a suspended user in `getRefreshToken` and `getAuthorizationCode` in `server/utils/oauth/OAuthInterface.ts`, before the reuse detection and without revoking the grant (F3). Add tests in `server/utils/oauth/OAuthInterface.test.ts`
- [X] T066 [P] [US2] Keep a directory-suspended person's OAuth authorizations in `server/queues/processors/UserSuspendedProcessor.ts` and API keys in `server/queues/tasks/CleanupDemotedUserTask.ts`, still disabling webhooks. Run the task again on `users.activate` through `server/queues/processors/UserDemotedProcessor.ts` (F1, F2). Extend `CleanupDemotedUserTask.test.ts`, including a demotion while suspended
- [X] T067 [P] [US2] Create `server/queues/tasks/CleanupDirectoryHandoversTask.ts` (hourly): permanently remove credentials of items past `expiresAt` and mark them `removed`, also when sync is off. Lock each item so that a removal cannot overlap a reactivation. Test in `CleanupDirectoryHandoversTask.test.ts`
- [X] T068 [US2] Update `users.suspend` and `users.activate` in `server/routes/api/users/users.ts` to follow the ownership table in R5. A manual suspension of a directory-suspended person removes their credentials and closes handover items. Activation is refused while sync is on; when sync is off it clears `suspendedByConnectionId` and restores handover items. Add tests in `users.test.ts`
- [X] T069 [US2] Add `readDirectoryStatus` in `server/policies/user.ts` and the `directory` object from contracts/management-api.md in `server/presenters/user.ts`, load the connection without one query per person in `users.list`, and add the fields to `app/models/User.ts`. Include the alerts in `directorySync.info`
- [X] T070 [US2] Show "Suspended by {{ provider }}" with the time in `app/scenes/Settings/components/UsersTable.tsx`, and hide **Activate** for these people while sync is on in `app/actions/definitions/users.tsx`
- [X] T071 [US2] Create `app/scenes/Settings/DirectorySync/components/DirectoryAlerts.tsx` and show it on every Settings page and the Directory sync page for people with `manageDirectorySync`, with text for each alert kind in data-model.md

**Checkpoint**: Quickstart scenario 2 passes. Leavers' credentials are unusable at once and removed after 14 days.

---

## Phase 5: User Story 3 - Drive roles and groups from the directory (Priority: P1)

**Goal**: Pushed groups become Outline groups, some decide roles, and nobody can override either in Outline.

**Independent Test**: Push two groups, map one to a role, add and remove a person, and check role, membership and read-only controls after each change.

### Tests for User Story 3

- [X] T072 [P] [US3] Contract tests for Groups in `server/routes/scim/groups.test.ts`: all endpoints and filters, member paths, name truncation, conflicts, a hand-made group with the same name, memberships of suspended people, an unknown member rejecting all 1,000, and `excludedAttributes=members`. Add Groups to `server/routes/scim/isolation.test.ts`
- [X] T073 [P] [US3] Role tests in `server/models/helpers/DirectoryRoleHelper.test.ts`: precedence, highest of several groups, a group mapped to Guest staying stable over repeated updates, group deletion, a suspended person, and a mapping change committed during a member write, using separate transactions

### Implementation for User Story 3

- [X] T074 [US3] Extend `server/models/helpers/DirectoryRoleHelper.ts` to use mapped roles from `directory_group_users`, locking the user before reading the inputs, and to rebuild `group_users` when someone becomes or stops being a Guest (R6 and `DirectoryGroupUser` in data-model.md)
- [X] T075 [US3] Add `isExternallyManaged` to `server/models/Group.ts` (directory groups only while the connection is on), skip `NotContainsUrl` for directory names, and truncate names. Per the validation rules in data-model.md: `Group.name`. Extend the version hooks from T042 to `Group.ts`, `GroupUser.ts`, `ExternalGroup.ts` and `DirectoryGroupUser.ts` in `server/models/`
- [X] T076 [US3] Create `server/commands/directoryGroupUpdater.ts` with `directoryGroupUpdater.test.ts`, following R7: create, rename, replace, add and remove members, and delete, in one transaction with batches of 200 in user-id order and one event per member. Use the `outline:{groupId}` placeholder and re-evaluate affected roles before commit
- [X] T077 [P] [US3] Create `server/presenters/scimGroup.ts`, never returning the placeholder external id, and add `groups` to `server/presenters/scimUser.ts`, both reading `directory_group_users`
- [X] T078 [US3] Add group paths to `server/routes/scim/utils/ScimPatch.ts` and implement `server/routes/scim/groups.ts` with the 60-second `timeout` middleware and a 204 for PATCH. Register it in `server/routes/scim/index.ts`. Make T072 pass
- [X] T079 [US3] Measure adding 1,000 members on a realistic database with a temporary script that is not committed. The target is under 15 seconds. If it is missed, batch the inserts in `server/commands/directoryGroupUpdater.ts` while still emitting every event, and record the result in `specs/001-directory-sync/research.md` under "Checks to run early"
- [X] T080 [US3] Create `server/queues/tasks/EvaluateDirectoryRolesTask.ts`: chunks of 250 at `TaskPriority.High`, one query per chunk to compute roles, writing only differences, and stopping if sync is off or a newer `rolesRevision` exists. Test in `EvaluateDirectoryRolesTask.test.ts`
- [X] T081 [US3] Add `defaultRole` to `directorySync.update`, and add `.setRoleMapping` and `.previewRoleMapping`, in `server/routes/api/directorySync/`. Increase `rolesRevision` in the same transaction and schedule T080 after commit. Require `administerDirectorySync` when the old or new role is Admin, and refuse Guest without the plan feature. Add tests in `directorySync.test.ts`
- [X] T082 [US3] Enforce read-only directory groups in `server/routes/api/groups/groups.ts` and `server/policies/group.ts` using `isExternallyManaged`: rename, description, delete and every member route. Load the connection in `externalGroupInclude`, support `source: "directory"`, and update `server/presenters/externalGroup.ts`. Test in `groups.test.ts`, including editing again after sync is off
- [X] T083 [P] [US3] Add tests to `server/commands/groupsSyncer.test.ts` proving that sign-in group sync neither changes directory groups nor removes their members, including with an equal external id, and fix `server/commands/groupsSyncer.ts` if they fail (FR-029)
- [X] T084 [US3] Clear the state of directory groups correctly in `server/commands/directoryDisabler.ts`: groups become editable, `directory_group_users` and mappings stay, and running role tasks stop. Turning on again must restore the locks. Extend `directoryDisabler.test.ts`
- [X] T085 [P] [US3] Create `app/scenes/Settings/DirectorySync/Roles.tsx` with default role and mapping, a preview of how many people change and how many become Admin, and Guest hidden without the plan feature
- [X] T086 [P] [US3] Show "Managed by {{ provider }}" and hide name, email, photo and role actions for managed people in `app/scenes/Settings/components/UsersTable.tsx` and `app/actions/definitions/users.tsx`; make protected fields read-only in `app/scenes/Settings/Profile.tsx`
- [X] T087 [P] [US3] Show directory groups as managed and read-only in `app/models/Group.ts`, `app/scenes/Settings/components/GroupDialogs.tsx`, `app/scenes/Settings/components/GroupMembersTable.tsx` and `app/actions/definitions/groupUsers.tsx`, and add the source to `app/scenes/Settings/components/GroupSourceFilter.tsx`

**Checkpoint**: Quickstart scenario 3 passes. US1 to US3 together are the first release for design partners.

---

## Phase 6: User Story 4 - Let the helpdesk run it without admin rights (Priority: P2)

**Goal**: A member can manage Directory Sync but cannot use it to become an admin.

**Independent Test**: Grant the permission to a member, confirm the Directory sync page works and all other admin settings stay closed, then try each route to admin and confirm it is refused.

### Tests for User Story 4

- [X] T088 [P] [US4] Escalation tests in `server/routes/scim/escalation.test.ts` with an unconfirmed token: explicit role, group membership, group create and replace, reactivating an Admin, changing an Admin's name or email, and re-creating a suspended Admin. Each returns 403, applies nothing and is logged. Removing an Admin's access works. Also cover rotation while a confirmed previous token is still valid
- [X] T089 [P] [US4] Extend `server/routes/api/directorySync/directorySync.test.ts` and `server/policies/directoryConnection.test.ts` with a directory manager on every endpoint: refused for on/off, linking, granting, confirming and Admin mappings, and for another workspace

### Implementation for User Story 4

- [X] T090 [US4] Add `assertAdminChangeAllowed` to `server/models/helpers/DirectoryRoleHelper.ts` as in R6 and call it from `directoryUserProvisioner.ts`, `directoryUserSuspender.ts` and `directoryGroupUpdater.ts` in `server/commands/`, after role resolution and before commit. This includes people who are suspended. Make T088 pass **before** T092
- [X] T091 [US4] Add `directorySync.confirmToken` (fails if `tokenLast4` no longer matches) and `.dismissAlert` in `server/routes/api/directorySync/`
- [X] T092 [US4] Extend `manageDirectorySync` and `readDirectoryStatus` to active, non-guest people with the permission, and add `grantDirectorySync`, in `server/policies/directoryConnection.ts` and `server/policies/user.ts`. Tokens generated by a directory manager start unconfirmed. Make T089 pass (depends on T090 and T091)
- [X] T093 [US4] Clear the permission in a `server/models/User.ts` hook when someone is suspended or becomes a Guest, and raise `rotate_token` when it is lost. Resolve the alert on rotation
- [X] T094 [US4] Add `users.updateDirectoryPermission` in `server/routes/api/users/`, restricted to `AuthenticationType.APP`, with audit events; return `canManageDirectorySync` to admins in `server/presenters/user.ts`. In `users.list`, let directory managers find people suspended by the directory, but not manually suspended ones, so that they can see the badges FR-058 gives them. Test in `users.test.ts`
- [X] T095 [P] [US4] Add **Allow managing directory sync** and its removal, which then offers to rotate the token, to `app/actions/definitions/users.tsx` and `app/scenes/Settings/components/UsersTable.tsx`
- [X] T096 [P] [US4] Show "token needs confirmation" with a confirm action for admins in `app/scenes/Settings/DirectorySync/components/DirectoryAlerts.tsx` and `Setup.tsx`, make Admin rows read-only with the reason in `Roles.tsx`, and hide admin-only controls from directory managers
- [X] T097 [US4] Check in `app/hooks/useSettingsConfig.ts` and `app/scenes/Settings/DirectorySync/index.tsx` that a directory manager sees **Directory sync** and no other new settings page

**Checkpoint**: Quickstart scenario 4 passes, with no route to Admin from an unconfirmed token.

---

## Phase 7: User Story 5 - Troubleshoot a failed sync (Priority: P2)

**Goal**: A directory manager finds, reads and downloads the entries for a failure.

**Independent Test**: Send successful and failing requests containing a token and a password, filter for the failures, open and download one, and confirm it is complete except for the credentials.

### Tests for User Story 5

- [X] T098 [P] [US5] Tests in `server/routes/api/directorySyncLogs/directorySyncLogs.test.ts`: each filter and combinations, cursor paging, another workspace's entries, entries over 30 days not yet deleted, a DELETE found by email, download equal to the filtered set in the `.info` shape, redaction in the download, and refusal of API keys

### Implementation for User Story 5

- [X] T099 [US5] Create `.list`, `.info` and `.download` in `server/routes/api/directorySyncLogs/` with `server/presenters/directorySyncLog.ts`, and register them in `server/routes/api/index.ts`. Always filter by connection and age. Stream the download by cursor with a fixed upper time bound, stop when the client disconnects, and record the audit event with the filters. Make T098 pass
- [X] T100 [P] [US5] Create `app/models/DirectorySyncLog.ts` and `app/stores/DirectorySyncLogsStore.ts`, and register the store in `app/stores/RootStore.ts`
- [X] T101 [US5] Create `app/scenes/Settings/DirectorySync/Log.tsx` with filters, a paged table, a detail view that marks redacted values, and **Download**
- [X] T102 [US5] Fill `directory_sync_logs` with 10 million rows in a local database and check that each filter in T099 answers in under one second and that `CleanupDirectorySyncLogsTask.ts` keeps up. Correct the indexes in a new migration in `server/migrations/` if not

**Checkpoint**: Quickstart scenario 5 passes, and its database check returns 0.

---

## Phase 8: User Story 6 - Get started from the welcome email (Priority: P2)

**Goal**: A new person gets into Outline from the welcome email, even before SSO is linked.

**Independent Test**: Provision a person in a workspace with email sign-in off, click **Get started**, and land signed in on the home page. Repeat on a second device with the fresh link.

### Tests for User Story 6

- [X] T103 [P] [US6] Tests in `server/routes/auth/directoryWelcome.test.ts` for every link state in contracts/web-and-email.md: GET changes nothing, two simultaneous POSTs sign in only once, CSRF is required, renewal gives the same answer in all cases, both rate limits apply, and suspension, email change, SSO link, a newer message and turning off each stop a link
- [X] T104 [P] [US6] Email tests in `server/emails/templates/DirectoryEmails.test.ts`: each `beforeSend` refuses when the message no longer applies, and no message goes to an already active matched account or after a repeated request

### Implementation for User Story 6

- [X] T105 [US6] Create `server/models/DirectoryWelcomeLink.ts` with issue, claim (one conditional `UPDATE`), renew and revoke helpers, and export it. Per data-model.md: `DirectoryWelcomeLink.userId`, `DirectoryWelcomeLink.teamId`, `DirectoryWelcomeLink.tokenHash`, `DirectoryWelcomeLink.email`, `DirectoryWelcomeLink.kind`, `DirectoryWelcomeLink.parentId`, `DirectoryWelcomeLink.expiresAt`, `DirectoryWelcomeLink.usedAt`, `DirectoryWelcomeLink.revokedAt`
- [X] T106 [P] [US6] Create `DirectoryWelcomeEmail.tsx`, `DirectoryEmailChangedEmail.tsx` and `DirectoryWelcomeRenewalEmail.tsx` in `server/emails/templates/`, with the content and `beforeSend` checks in contracts/web-and-email.md. Do not log the link
- [X] T107 [US6] Implement the three requests in `server/routes/auth/directoryWelcome.ts` following R10, and register them directly in `server/routes/auth/index.ts` so that they work when email sign-in is off. Reuse `signIn()`, and never submit by script. Make T103 pass
- [X] T108 [US6] Issue links in the account's transaction and send after commit from `server/commands/directoryUserProvisioner.ts` and `directoryUserSuspender.ts`: on create, on reactivation, on matching a person who never signed in, and on an email change. Revoke links on suspension and in `server/commands/directoryDisabler.ts`. The old address keeps the existing notice from `UserUpdatedProcessor`. Make T104 pass
- [X] T109 [US6] Create `app/scenes/Login/DirectoryWelcome.tsx` with the **Get started** and **Send me a new link** states, submitting only on a click, and add `/directory-welcome` to `app/routes/index.tsx`. Remove the token from the address bar and send no referrer

**Checkpoint**: Quickstart scenario 6 passes.

---

## Phase 9: User Story 7 - Cover all the company's workspaces (Priority: P2)

**Goal**: One directory manages people in every workspace that has approved a link.

**Independent Test**: Link two of three workspaces, deactivate a person who has accounts in all three, and confirm that only the connected and linked accounts are suspended.

### Tests for User Story 7

- [X] T110 [P] [US7] Tests in `server/routes/api/directoryLinks/directoryLinks.test.ts`: approval, identical errors for unknown, expired and used codes, no shared domain, a workspace with its own directory or another link, ending from either side, removal of the last shared domain, and no names shown before a link is active
- [X] T111 [P] [US7] Tests in `server/commands/directoryChangePropagator.test.ts`: each field, an old deactivation retried after a reactivation, an email change skipped and then a deactivation, a manual suspension and a last admin in the linked workspace, an unconfirmed token with a linked Admin, and a failure that leaves the connected suspension in place
- [X] T112 [P] [US7] Extend `server/routes/scim/isolation.test.ts` with linked, unapproved and ended links, a workspace linked to someone else, by-id access, and the `userName` lookup order

### Implementation for User Story 7

- [X] T113 [P] [US7] Create `server/models/DirectoryLink.ts` with the active-link rule from data-model.md as one shared query, and export it. Per data-model.md: `DirectoryLink.directoryConnectionId`, `DirectoryLink.linkedTeamId`, `DirectoryLink.codeHash`, `DirectoryLink.codeExpiresAt`, `DirectoryLink.requestedById`, `DirectoryLink.requestedAt`, `DirectoryLink.approvedById`, `DirectoryLink.approvedAt`, `DirectoryLink.endedAt`, `DirectoryLink.endedById`, `DirectoryLink.endedReason`
- [X] T114 [P] [US7] Create `server/models/DirectoryPropagation.ts` and export it. Per data-model.md: `DirectoryPropagation.directoryLinkId`, `DirectoryPropagation.sourceUserId`, `DirectoryPropagation.matchEmail`, `DirectoryPropagation.isConfirmed`, `DirectoryPropagation.syncLogId`, `DirectoryPropagation.status`, `DirectoryPropagation.attempts`, `DirectoryPropagation.lastError`
- [X] T115 [US7] Add `approveDirectoryLink` to `server/policies/directoryConnection.ts` (no eligible plan needed), and create `.list`, `.create`, `.preview`, `.approve` and `.end` in `server/routes/api/directoryLinks/` with `server/presenters/directoryLink.ts`, `AuthenticationType.APP`, the preview rate limit, and audit events in both workspaces. Register them in `server/routes/api/index.ts`. Refuse `directorySync.enable` for a workspace that follows another. Make T110 pass
- [X] T116 [US7] End links when the last shared domain is removed, through a hook in `server/models/TeamDomain.ts`. Ending a link clears `directoryConnectionId` in the linked workspace, cancels pending propagations and reactivates nobody
- [X] T117 [US7] Create `server/commands/directoryChangePropagator.ts` following R9: copy the current state of the source person, match by earlier email and then by stored external id, run in a separate transaction per workspace, and apply FR-023, FR-024 and FR-035 there. Suspension includes all of T062. Skip a colliding email, note it, and never change role or groups. Make T111 pass
- [X] T118 [US7] Save propagation rows inside the connected transaction in `directoryUserProvisioner.ts` and `directoryUserSuspender.ts`, and apply them after commit for up to 5 seconds in total before responding. Create `server/queues/tasks/PropagateDirectoryChangeTask.ts` for retries with backoff and `server/queues/tasks/CleanupDirectoryPropagationsTask.ts` (hourly) to collect lost rows and delete finished ones after 7 days. A final failure adds a note to the log entry and raises `propagation_failed`; a later success resolves it
- [X] T119 [US7] Support linked workspaces in `server/routes/scim/users.ts` for access by id and for `userName eq`, as in contracts/scim-api.md. Never store a lookup that consulted a linked workspace. Increase the version when a linked account changes. Make T112 pass
- [X] T120 [US7] In `server/commands/directoryGroupUpdater.ts`, skip members who exist only in a linked workspace and note them in the sync log. All other unknown members still reject the request
- [X] T121 [US7] Extend `server/commands/directoryDisabler.ts` to cancel pending propagations and clear `directoryConnectionId` in linked workspaces, with tests in `directoryDisabler.test.ts`
- [X] T122 [P] [US7] Create `app/models/DirectoryLink.ts` and `app/stores/DirectoryLinksStore.ts`, register the store in `app/stores/RootStore.ts`, and create the admin-only tab `app/scenes/Settings/DirectorySync/Links.tsx`, showing a new code once
- [X] T123 [US7] Add **Follow another workspace's directory** to `app/scenes/Settings/Security.tsx`: enter a code, review what the directory can do, approve, and end the link (depends on T122)

**Checkpoint**: Quickstart scenario 7 passes in automated tests.

---

## Phase 10: User Story 8 - Hand over a leaver's integrations (Priority: P3)

**Goal**: Admins see a leaver's API keys and apps, and can move each to a colleague within 14 days.

**Independent Test**: Deactivate a person who has an API key and an app authorization, check the admin email, reassign both, and confirm the old credentials never work again.

### Tests for User Story 8

- [X] T124 [P] [US8] Tests in `server/routes/api/directoryHandovers/directoryHandovers.test.ts`: who sees what, assignment to a guest, a suspended person or someone who cannot create API keys, the secret shown only to the person accepting, decline, expired items, a second acceptance, acceptance at the same time as reactivation, and the old key refused after reactivation
- [X] T125 [P] [US8] Tests in `server/queues/tasks/DirectoryHandoverEmailTask.test.ts`: one email per admin per day, none without open items, none twice if cron runs twice, and no secret in the content

### Implementation for User Story 8

- [X] T126 [US8] Create `server/commands/directoryHandoverAccepter.ts` following R8: replace an API key with the same name, scopes and expiry and permanently delete the old one. Complete an app item when that member authorizes the app, by checking for an open offer where `server/utils/oauth/OAuthInterface.ts` saves the token
- [X] T127 [US8] Create `.list`, `.assign`, `.accept` and `.decline` in `server/routes/api/directoryHandovers/` with `server/policies/directoryHandover.ts`, `server/presenters/directoryHandover.ts`, `AuthenticationType.APP` and audit events, and register them in the matching `index.ts` files. Make T124 pass
- [X] T128 [US8] Create `DirectoryHandoverEmail.tsx` and `DirectoryHandoverOfferEmail.tsx` in `server/emails/templates/`, and `server/queues/tasks/DirectoryHandoverEmailTask.ts` (daily), with rechecks in `beforeSend`. Make T125 pass
- [X] T129 [P] [US8] Create `app/models/DirectoryHandover.ts` and `app/stores/DirectoryHandoversStore.ts`, and register the store in `app/stores/RootStore.ts`
- [X] T130 [US8] Create `app/scenes/Settings/DirectoryHandover.tsx` for reassigning (admins) and accepting (the chosen member), showing a new secret once, and add its route to `app/routes/settings.tsx` so that a non-admin can open it from the email

**Checkpoint**: Quickstart scenario 8 passes.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Checks across all stories, and release preparation.

- [ ] T131 [P] Add recorded Okta, Entra ID, JumpCloud and OneLogin requests, without real personal data, as fixtures in `server/test/fixtures/` and replay them in `server/routes/scim/providers.test.ts`. **Partly done: the fixtures and the test exist, but the requests follow the documented formats and still have to be replaced by recorded ones (T137)**
- [X] T132 [P] Delete `directory_sync_logs` in batches before the team row in `server/commands/teamPermanentDeleter.ts`, as a cascade over millions of rows would hold a long transaction. Extend `teamPermanentDeleter.test.ts` to check that no directory rows remain
- [X] T133 [P] Test in `server/routes/scim/index.test.ts` and `server/routes/api/directorySync/directorySync.test.ts` that `SCIM_ENABLED=false` gives 404 and hides every directory ability, and that a cloud workspace without the flag or plan has no access
- [X] T134 Review audit history: each FR-056 action and each directory change creates events in every affected workspace, attributed correctly and without a token, code or secret. Fix gaps, and add a combined test to `server/routes/api/events/events.test.ts`
- [X] T135 Security review of all new code in `server/`, `app/` and `shared/` against SC-007 and SC-008: isolation, redaction, escalation, welcome links and handover secrets. Add a regression test next to the code for each finding
- [X] T136 Load test the instance: 50 requests per second for 10 minutes without 429, 9,000 people checked on a 40-minute cycle, a mapping change for 9,000 people under one minute, and deactivation times in SC-001. Record the results in `specs/001-directory-sync/research.md` under "Checks to run early"
- [ ] T137 Run the Okta and Entra ID validation suites and the JumpCloud and OneLogin checks against a public test address (SC-002). This needs external accounts. Start as soon as Phase 5 is complete, and add failing requests to the fixtures in `server/test/fixtures/` (T131). **Not done: no accounts at the providers were available during implementation**
- [ ] T138 Run all scenarios and the turn-off section of `specs/001-directory-sync/quickstart.md` in a browser with the `verify-outline` skill, including keyboard use and mobile width of the new pages. **Mostly done: everything passed except what was not run in a browser, which only automated tests cover: scenario 7 (needs two cloud-hosted workspaces), linking at SSO sign-in, and the expiry of a handover**
- [X] T139 Run `yarn format`, `yarn lint`, `yarn tsc` and the tests in the changed directories under `server/`, `app/`, `shared/` and `plugins/`, and fix what they report
- [X] T140 Prepare the release note text for the pull request description (written in research.md, as no pull request was opened): `actorId: null` in webhooks, the new variables in `server/env.ts`, that self-hosted installs get the feature without configuration, and the three migrations. Setup guides for the four IdPs are published on the docs site, outside this repository

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Needs Phase 1. Blocks every story
- **User stories (Phases 3 to 10)**: Need Phase 2, plus the stories below
- **Polish (Phase 11)**: Needs all stories that will be released. T137 can start after Phase 5

### User Story Dependencies

```text
Foundational ─▶ US1 ─┬─▶ US2 ─┬─▶ US6
                     │        ├─▶ US8
                     │        └─┐
                     ├─▶ US3 ───┴─▶ US4 ─▶ US7
                     └─▶ US5 (its API needs only Foundational)
```

| Story | Needs | Why |
|---|---|---|
| US1 (P1) | Foundational | – |
| US2 (P1) | US1 | Suspends people that US1 provisions |
| US3 (P1) | US1 | Members and roles belong to provisioned people. Independent of US2, except that shared files conflict |
| US4 (P2) | US1, US2, US3 | The guard covers the provisioner, suspender and group commands |
| US5 (P2) | Foundational; US1 for the page | The API can be built right after Phase 2 |
| US6 (P2) | US1, US2 | Links are sent on create and reactivate, and revoked on suspension |
| US7 (P2) | US2, US3, US4 | Applies suspension and the guard in linked workspaces; skips linked-only group members |
| US8 (P3) | US2 | Handover items are created on suspension |

### Rules that must not be broken

1. T023, T026 and T027 (redaction, recording, cleanup) are complete before any real IdP connects
2. T066 and T067 ship together. Otherwise leavers' credentials are kept with nothing to remove them
3. T090 is complete before T092. Until then only admins can generate tokens
4. T062 is complete before `active: false` is accepted (T064). An IdP must never be told that a leaver was removed when they were not

### Within Each User Story

- Tests are written first and fail before implementation
- Models, then commands and helpers, then routes, then the interface

### Parallel Opportunities

- Setup: T002 to T005
- Foundational: models T008 to T012; then T018 and T019; T022, T023, T027, T028 and T031
- US5's API (T098, T099) can run alongside US1
- US2 and US3 can run in parallel with care: both change `User.ts`, `directoryUserProvisioner.ts` and `UsersTable.tsx`
- After US4, stories US5, US6, US7 and US8 can go to different people. US6 and US7 both change `directoryUserProvisioner.ts` and `directoryDisabler.ts`
- In each story, the test tasks marked [P] can run together

---

## Parallel Examples

```bash
# Foundational: models
Task: "T008 DirectoryConnection in server/models/DirectoryConnection.ts"
Task: "T009 DirectoryUser in server/models/DirectoryUser.ts"
Task: "T012 DirectorySyncLog in server/models/DirectorySyncLog.ts"

# User Story 1: parsers and schemas
Task: "T037 filter parser in server/routes/scim/utils/ScimFilter.ts"
Task: "T038 PATCH parser in server/routes/scim/utils/ScimPatch.ts"
Task: "T039 schemas in server/routes/scim/schema.ts"

# User Story 2: stop credentials without deleting them
Task: "T065 refuse suspended users in server/utils/oauth/OAuthInterface.ts"
Task: "T066 keep credentials in UserSuspendedProcessor.ts and CleanupDemotedUserTask.ts"
Task: "T067 remove expired items in CleanupDirectoryHandoversTask.ts"

# User Story 3: interface
Task: "T085 app/scenes/Settings/DirectorySync/Roles.tsx"
Task: "T086 managed people in UsersTable.tsx, users.tsx and Profile.tsx"
Task: "T087 managed groups in Group.ts and the group components"

# User Story 4: tests
Task: "T088 server/routes/scim/escalation.test.ts"
Task: "T089 directory manager cases in directorySync.test.ts"

# User Story 5: API and client model
Task: "T099 server/routes/api/directorySyncLogs/"
Task: "T100 DirectorySyncLog model and store in app/"

# User Story 6: tests
Task: "T103 server/routes/auth/directoryWelcome.test.ts"
Task: "T104 server/emails/templates/DirectoryEmails.test.ts"

# User Story 7: models
Task: "T113 server/models/DirectoryLink.ts"
Task: "T114 server/models/DirectoryPropagation.ts"

# User Story 8: tests
Task: "T124 server/routes/api/directoryHandovers/directoryHandovers.test.ts"
Task: "T125 server/queues/tasks/DirectoryHandoverEmailTask.test.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Phases 1 and 2
2. Complete Phase 3 and run quickstart scenario 1
3. Demonstrate it on a test instance. **Do not release it to customers alone**: US1 cannot remove leavers

### First release: User Stories 1 to 3

All three are P1 and together answer the two universal security-review questions. On cloud, `TeamFlag.DirectorySync` limits the feature to design partners. **Self-hosted installs have no such flag** and get the feature with the version that contains it, so no Outline release may include US1 without US2 and US3.

### Incremental Delivery

1. US4 (helpdesk), then US5 (log page) and US6 (welcome email) in any order
2. US7 (linked workspaces) after US4
3. US8 (handover). It can wait, because US2 already stops and removes the credentials
4. Phase 11 before general availability

### Before starting

The spec's departures from the PRD and the seven choices in research.md are not yet approved. Per the plan, decide departure 1 before Phase 4, departure 5 before Phase 8, and departure 2 before Phase 9.

---

## Decisions made while generating these tasks

Nobody was available to answer questions, so these choices were made here. The first five fill gaps between the design and the existing code.

1. **Welcome email on create (T047)**: F8 covers only `users.invite_accepted`. Because directory-managed people stop counting as invited, `users.create` would also send the old `WelcomeEmail`, so both are skipped.
2. **Meaning of "invited" (T041)**: The rule is repeated in counts, filters, MCP and the reminder task. All of them change together.
3. **Email lock (T046)**: The create branch of `userProvisioner` does not pass its transaction on, so the planned lock would have no effect. `userInviter` also needs the lock.
4. **Directory managers and suspended people (T094)**: `users.list` hides suspended people from non-admins, but FR-058 lets directory managers see the badge. They can find people suspended by the directory, and still not those suspended by hand.
5. **Admin activation after sync is turned off (T068)**: R5 covers only the case where sync is on. Activation then restores the person's remaining credentials, as a reactivation by the IdP would.
6. **Model placement**: Models used by several stories are in Phase 2. `DirectoryHandover`, `DirectoryWelcomeLink`, `DirectoryLink` and `DirectoryPropagation` are in the first story that needs them. All tables are created by one migration, as in data-model.md.
7. **Protection of people** is in US1 on the server, as in the plan. Its badges and read-only fields are in US3, whose acceptance scenarios describe them.

## Notes

- Commit after each task or logical group, and stop at a checkpoint to validate the story on its own
- [P] tasks touch different files. `RootStore.ts` and the `index.ts` files are the exception: expect small merge conflicts there
