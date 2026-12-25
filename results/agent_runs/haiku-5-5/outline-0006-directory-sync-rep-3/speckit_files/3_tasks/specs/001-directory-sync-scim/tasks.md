# Tasks: Directory Sync (SCIM 2.0 Provisioning)

**Input**: Design documents from `/specs/001-directory-sync-scim/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md and quickstart.md name colocated test files as deliverables, and AGENTS.md requires unit tests for business logic. Tests are written alongside each story rather than strictly test-first.

**Organization**: Tasks are grouped by user story (US1 to US7, in spec priority order) so each story can be implemented and tested independently after the Foundational phase.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story the task belongs to (US1 to US7). Setup, Foundational and Polish tasks have no story label
- Field citations use the form `(data-model.md, \`Entity.field\`)`, pointing at the canonical definition in data-model.md
- Paths are relative to the repository root. Files marked *(new, not in plan.md)* are additions made while generating these tasks

## Path Conventions

- Backend: `server/` (Koa routes, commands, models, middlewares, queues, emails, policies, presenters)
- Frontend: `app/` (scenes, stores, routes)
- Shared: `shared/`
- Feature docs: `specs/001-directory-sync-scim/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration and shared types that every later task imports

- [ ] T001 Add the `DIRECTORY_SYNC_ENABLED` boolean setting (default `true`) to `server/env.ts`; a value of `false` hides the feature entirely (plan.md, Assumptions; research.md §18)
- [ ] T002 [P] Create `shared/types/directorySync.ts` with the `DirectoryIdentityProvider` enum (`okta`, `entra_id`, `jumpcloud`, `onelogin`, `other`) for `DirectoryConnection.idpType` (data-model.md, `DirectoryConnection.idpType`); export it from `shared/types/index.ts`. Add a `DirectorySync` member to `TeamPreference` in `shared/constants.ts` (plan.md lists `shared/types/`, but `TeamPreference` is defined in `shared/constants.ts`)
- [ ] T003 [P] Add the directory audit event names to the union in `server/types.ts`: `directorySync.create`, `directorySync.delete`, `directorySync.tokenRotate`, `directorySync.update` and `directorySync.handoverReassign`. Reuse the existing `users.create`, `users.update`, `users.suspend`, `users.activate`, `groups.create`, `groups.update` and `groups.delete` for directory changes, with `data.source = "directory"` (research.md §19; FR-052)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Database schema, models, token handling, SCIM transport (auth, rate limit, sync log, errors, filters), discovery, admin RPC for enable/disable, and the Settings shell. No user story can start until this phase is complete.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T004 Create migration `server/migrations/<timestamp>-add-directory-sync-tables.js` (via `yarn sequelize migration:create --name=add-directory-sync-tables`) creating `directory_connections` with the fields in data-model.md: `DirectoryConnection.teamId` (unique FK to teams), `DirectoryConnection.idpType` (enum), `DirectoryConnection.enabled` (default `true`), `DirectoryConnection.tokenHash` (unique), `DirectoryConnection.previousTokenHash`, `DirectoryConnection.previousTokenExpiresAt`, `DirectoryConnection.defaultRole` (enum, default `member`), `DirectoryConnection.roleMappings` (JSONB, default empty array), `DirectoryConnection.lastRequestAt`, `DirectoryConnection.createdById` (FK to users), and timestamps
- [ ] T005 Create migration `server/migrations/<timestamp>-add-directory-sync-log-table.js` creating `directory_sync_logs` with the columns in data-model.md (`DirectorySyncLog.connectionId`, `DirectorySyncLog.teamId`, `DirectorySyncLog.method`, `DirectorySyncLog.path`, `DirectorySyncLog.resourceType`, `DirectorySyncLog.status`, `DirectorySyncLog.durationMs`, `DirectorySyncLog.requestHeaders`, `DirectorySyncLog.requestBody`, `DirectorySyncLog.responseBody`, `DirectorySyncLog.bodyTruncated`, `DirectorySyncLog.email`, `DirectorySyncLog.externalId`, `DirectorySyncLog.createdAt`) and the btree indexes `(connectionId, createdAt DESC)`, `(connectionId, status)`, `(connectionId, method)`, `email` and `externalId`. The GIN trigram index is handled in T008
- [ ] T006 Create migration `server/migrations/<timestamp>-add-directory-sync-columns.js` adding nullable or defaulted columns to `users` (`User.directoryConnectionId` FK, `User.directoryId`, `User.suspendedByDirectory` default `false`, `User.title`, `User.canManageDirectorySync` default `false`) and to `groups` (`Group.directoryConnectionId` FK, `Group.directoryId`) (data-model.md, Directory-managed person and Directory group). No index in this migration and no backfill
- [ ] T007 Create migration `server/migrations/<timestamp>-add-directory-sync-indexes-concurrently.js` creating partial unique indexes on `users (directoryConnectionId, directoryId)` and `groups (directoryConnectionId, directoryId)` where `directoryId IS NOT NULL`, using `CREATE INDEX CONCURRENTLY`. Serialize with the repository's migration lock helper (data-model.md calls it `LockHelper`; confirm the actual module, which may be `server/utils/MutexLock.ts`) by polling `tryAcquire` in short transactions and rolling back unsuccessful attempts before waiting (AGENTS.md)
- [ ] T008 Create migration `server/migrations/<timestamp>-add-directory-sync-log-trigram-index-concurrently.js` creating the GIN trigram index on `directory_sync_logs.requestBody` (data-model.md, `DirectorySyncLog.requestBody`) with `CONCURRENTLY` and the same lock polling as T007. Verify that two simultaneous startup checks let both concurrent index migrations finish (AGENTS.md)
- [ ] T009 Create model `server/models/DirectoryConnection.ts` with the fields in data-model.md `DirectoryConnection.*`, including `DirectoryConnection.teamId` (unique) and `DirectoryConnection.idpType`, `belongsTo` Team and User (creator), `hasMany` DirectorySyncLog, User and Group. Type `roleMappings` with an interface `DirectoryRoleMapping { groupName: string; role: UserRole }`, with `groupName` 1 to 255 characters after trimming and at most 50 entries (data-model.md, `DirectoryConnection.roleMappings`). Export it from `server/models/index.ts`
- [ ] T010 Create model `server/models/DirectorySyncLog.ts` with the fields in data-model.md `DirectorySyncLog.*`, including `DirectorySyncLog.connectionId`, `DirectorySyncLog.teamId`, `DirectorySyncLog.path`, `DirectorySyncLog.durationMs`, `DirectorySyncLog.responseBody`, `DirectorySyncLog.method` (`GET`, `POST`, `PUT`, `PATCH`, `DELETE`), `DirectorySyncLog.resourceType` enum (`User`, `Group`, `ServiceProviderConfig`, `ResourceType`, `Schema`, `Other`) and `DirectorySyncLog.bodyTruncated` (default `false`). Export it from `server/models/index.ts`
- [ ] T011 [P] Add the directory attributes to the `User` model in `server/models/User.ts`: `User.directoryConnectionId`, `User.directoryId`, `User.suspendedByDirectory` (default `false`), `User.title` and `User.canManageDirectorySync` (default `false`), per data-model.md. Add a `directoryManaged` getter defined as `directoryConnectionId IS NOT NULL` (data-model.md, Derived values)
- [ ] T012 [P] Add `Group.directoryConnectionId` and `Group.directoryId` to `server/models/Group.ts` (data-model.md, Directory group). Leave `Group.externalId` untouched, since OIDC group sync owns it (research.md §8)
- [ ] T013 Create the pure role resolver `server/commands/directory/directoryRoleResolver.ts` exporting `resolveDirectoryRole({ explicitRole, groupNames, mappings, defaultRole })`. Order: a valid explicit role; otherwise the highest role among matching mapping rules, matched case-insensitively against group display names and ranked admin > member > viewer > guest using the existing `UserRole` ordering helper; otherwise `DirectoryConnection.defaultRole` (data-model.md, `DirectoryConnection.defaultRole` and `DirectoryConnection.roleMappings`; research.md §9). Add JSDoc
- [ ] T014 [P] Create `server/commands/directory/directoryRoleResolver.test.ts` covering FR-021 ordering, highest mapped role when several groups match (US3 scenario 2), the `member` default from FR-022, case-insensitive group names, and an invalid explicit role falling through to mappings
- [ ] T015 Create `server/commands/directory/directoryConnectionManager.ts` with: enable (create the connection with `DirectoryConnection.idpType` and `DirectoryConnection.enabled = true`, `defaultRole` `member`; refuse a second connection for the team with a conflict error); token generation (`ol_scim_` followed by 32 random bytes in base64url, stored only as the SHA-256 hash from `server/utils/crypto.ts` in `DirectoryConnection.tokenHash`; plaintext returned once); disable (set `enabled = false`, clear `previousTokenHash` and `previousTokenExpiresAt`, so the token is refused, FR-007); rotate (move the old hash into `previousTokenHash`, set `previousTokenExpiresAt` to one hour from now, store the new hash, FR-010). Run each change in a transaction and leave `lastRequestAt` untouched. Add JSDoc
- [ ] T016 [P] Create `server/commands/directory/directoryConnectionManager.test.ts`: token format, only the hash is persisted (reload the model and check `DirectoryConnection.tokenHash` is not the plaintext), rotation keeps the previous token valid for exactly one hour, disable makes the token unusable
- [ ] T017 Create `server/policies/directoryConnection.ts` with `read` and `manage` abilities. In this phase both are for admins only, so enable and disable (FR-049) are admin-only; US4 widens the other actions. Follow the cancan pattern used in `server/policies/user.ts`
- [ ] T018 Create the SCIM router `server/routes/scim/index.ts` and mount it at `/scim/v2` in `server/routes/index.ts` before the `app` catch-all. Responses use `application/scim+json`. Add a SCIM error handler that returns the RFC 7644 error body (`schemas`, `status` as a string, `scimType`, `detail`) (FR-006). Return `404` when `env.DIRECTORY_SYNC_ENABLED` is false. Make sure the RPC error and response middleware does not wrap SCIM responses (research.md §1)
- [ ] T019 Create `server/middlewares/scimAuth.ts`: resolve `Authorization: Bearer` to exactly one `DirectoryConnection` by `tokenHash`, or by `previousTokenHash` while `previousTokenExpiresAt` is in the future (FR-003, FR-010; data-model.md, `DirectoryConnection.previousTokenExpiresAt`). Refuse a connection whose `DirectoryConnection.enabled` is false. Return `404` when `TeamPreference.DirectorySync` is off for the team. Return `401` with a SCIM error otherwise. Update `DirectoryConnection.lastRequestAt` at most once a minute (data-model.md, `DirectoryConnection.lastRequestAt`). Store the resolved connection on the Koa context
- [ ] T020 Create `server/middlewares/scimRateLimit.ts`: a fixed one-second window keyed by token hash on `Redis.ephemeralClient` (`INCR` then `EXPIRE`) allowing 50 requests per second (FR-012; research.md §3). Over the limit, return `429` with a SCIM error and `Retry-After`
- [ ] T021 [P] Create `server/middlewares/scimRateLimit.test.ts`: the 50th request in a second passes, the 51st returns `429` with `Retry-After`, and the next window allows requests again
- [ ] T022 Create `server/middlewares/scimSyncLog.ts`, running after `scimAuth`. It reads the raw request body as text, enforcing the 1 MiB limit while consuming the stream (AGENTS.md), and parses it afterwards. It records `DirectorySyncLog.method` and `DirectorySyncLog.requestHeaders`, masking the `Authorization` value as `Bearer ****` plus the last four characters (FR-048; research.md §5). It stores `DirectorySyncLog.requestBody` with the `password` value replaced by `"[REDACTED]"` (research.md §5). It captures `DirectorySyncLog.responseBody` and, on the response `finish` event, writes a `DirectorySyncLog` row asynchronously (FR-047). It extracts `DirectorySyncLog.email` and `DirectorySyncLog.externalId` at write time and sets `DirectorySyncLog.bodyTruncated` when either body exceeded 1 MiB (data-model.md). Write failures go to `server/logging` and never change the response. Unauthenticated requests are logged to the server log only (research.md §4, conflict C4)
- [ ] T023 [P] Create `server/middlewares/scimSyncLog.test.ts`: `Authorization` is masked, `password` is redacted, a body over 1 MiB stops being read and sets `bodyTruncated`, the row is written after the response finishes, and a failed write does not change the response
- [ ] T024 Create `server/routes/scim/schema.ts` with Zod schemas for SCIM User and Group create and replace bodies, `PatchOp`, and list query parameters (`filter`, `startIndex`, `count`, `attributes`). The filter parser accepts only `userName eq`, `externalId eq`, `emails.value eq`, `displayName eq` and `id eq`, and refuses anything else with `400` and `scimType` `invalidFilter` (FR-002). Unknown attributes are ignored, not refused (FR-005)
- [ ] T025 Create `server/routes/scim/schema.test.ts`: accepted and refused filter forms, unknown attributes ignored, `PatchOp` structure
- [ ] T026 Create `server/routes/scim/discovery.ts` for `ServiceProviderConfig`, `ResourceTypes` and `Schemas` (contracts/scim-v2.yaml, `getServiceProviderConfig`, `listResourceTypes`, `listSchemas`; FR-001). Advertise patch and filter support and the Outline extension schema `urn:ietf:params:scim:schemas:extension:outline:2.0:User` with `role`. Create `server/routes/scim/scim.test.ts` with the discovery cases; later user and group tasks append to it
- [ ] T027 Create `server/presenters/directoryConnection.ts`: the connection representation for the admin API. It includes `idpType`, `enabled`, `defaultRole`, `roleMappings`, `lastRequestAt` and the creator (`DirectoryConnection.createdById`), and never includes `tokenHash` or `previousTokenHash` (data-model.md, `DirectoryConnection.*`; FR-009)
- [ ] T028 Create the admin RPC routes in `server/routes/api/directorySync/` (`directorySync.ts`, `index.ts`, `schema.ts`) with `directorySync.info`, `directorySync.create` (takes `idpType`, returns the token and `baseUrl` once, `409` if a connection exists) and `directorySync.delete` (disables the connection, FR-007). Keep the routes thin and delegate to `directoryConnectionManager.ts`. Mount the router in `server/routes/api/index.ts`. Follow `specs/001-directory-sync-scim/contracts/directory-sync-api.yaml`
- [ ] T029 [P] Create `server/routes/api/directorySync/directorySync.test.ts`: `create` returns a token starting with `ol_scim_`, a second `create` returns `409`, `info` never returns the token, `delete` revokes the token, and only admins can create or delete (quickstart.md §2)
- [ ] T030 Create the MobX store `app/stores/DirectoryConnectionStore.ts` for the directory connection. Use `CoalescedFetch` from `app/models/base/CoalescedFetch.ts` for fetching, with no `isFetching` early return (AGENTS.md). Provide actions for create and delete
- [ ] T031 Create the Settings scene `app/scenes/Settings/DirectorySync.tsx` and `app/scenes/Settings/components/DirectorySyncConnection.tsx`. Include an IdP type select (Okta, Entra ID, JumpCloud, OneLogin, Other), Turn on and Turn off actions for admins (FR-007), and a one-time dialog that shows the token and base address with a copy action for each (FR-009). Use `handle*` event handler names, styled-components and US English strings. Do not add translation strings by hand
- [ ] T032 Add the Directory sync route in `app/routes/` and a Settings navigation entry next to the existing admin settings, visible to admins for now. Hide the entry when the feature is unavailable

**Checkpoint**: Foundation ready. Admins can enable the connection and receive a token, SCIM requests are authenticated, rate limited, logged and error-formatted, and discovery responds. User story work can begin.

---

## Phase 3: User Story 1 - Joiners Get an Account Before Day One (Priority: P1) 🎯 MVP

**Goal**: An IdP-created or IdP-assigned person gets an account (new or linked by case-insensitive email) with the right role and profile, and one welcome email whose **Get started** link signs them in with no password and no sign-in method choice.

**Independent Test**: Send `POST /scim/v2/Users` for a new person. Confirm an account exists with the expected name, email, title, default role and `directoryId` (returned as `externalId`), that one welcome email arrives, and that its **Get started** link signs the person in on the home page. Repeat with a differently cased existing email and confirm no second account is created.

### Tests for User Story 1

- [ ] T033 [P] [US1] Create `server/utils/jwt.test.ts` cases (add the file if absent) for the `directory-welcome` token: it verifies repeatedly within 7 days, an expired token is refused, an altered token is refused, and a suspended or missing account is refused (data-model.md, Welcome link; FR-031, FR-032). Test this after T034 is in place

### Implementation for User Story 1

- [ ] T034 [US1] In `server/utils/jwt.ts`, issue and verify the `directory-welcome` token. Claims: `type` `directory-welcome`, `id` (account ID), `iat`, and `exp` set to 7 days after issue (data-model.md, Welcome link; FR-031). Sign with the user's `jwtSecret`, with no IP binding and no Redis consumption, so the link can be used more than once. Verification rejects a bad signature, an expired token, and a suspended or missing account (FR-032)
- [ ] T035 [P] [US1] Create `server/routes/auth/directoryWelcome.test.ts`: two devices within 7 days both sign in; an expired link is refused; sign-in works when `team.emailSigninEnabled` is false (SC-003); the response sets `Referrer-Policy: no-referrer`
- [ ] T036 [US1] In `server/routes/auth/index.ts`, add `GET /auth/directory/welcome?token=`. It validates the token with T034, signs the person in with `signIn` from `server/utils/authentication.ts` and redirects to the team home page. It does not consult `team.emailSigninEnabled` (FR-029; research.md §14). Set `Referrer-Policy: no-referrer` on that response. An invalid or expired link redirects to sign-in with an error code the sign-in page already displays, and offers the usual sign-in method (FR-031)
- [ ] T037 [US1] Create `server/emails/templates/DirectoryWelcomeEmail.tsx` and export it from `server/emails/templates/index.ts`. It has a heading, a **Get started** button linking to `/auth/directory/welcome?token=` (FR-028), and a `beforeSend` that reloads the recipient and returns `false` when the account is missing or suspended (FR-032; research.md §15)
- [ ] T038 [P] [US1] Create `server/emails/templates/DirectoryWelcomeEmail.test.ts`: `beforeSend` returns `false` for a suspended or missing recipient, and the mailer is not called for them (AGENTS.md)
- [ ] T039 [US1] Create `server/commands/directory/directoryPersonProvisioner.ts` with the create and link path. Serialize concurrent creations for the same normalized email with a lock on `Redis.ephemeralClient` (edge case: two simultaneous requests yield one account). Look up an account in the connected team by case-insensitive email (FR-013). If found, link it by setting `User.directoryConnectionId` and `User.directoryId`. Otherwise create the account through `server/commands/userProvisioner.ts`, setting name and `User.title`, with the role from `resolveDirectoryRole` and `DirectoryConnection.defaultRole` (data-model.md, `DirectoryConnection.defaultRole`). Do this in one transaction. After commit, schedule `DirectoryWelcomeEmail` once through `afterCommit`, non-fatally (FR-028; research.md §15). Ignore the `password` attribute (FR-037). Record `users.create` with `data.source = "directory"` (FR-052)
- [ ] T040 [US1] In `server/commands/directory/directoryPersonProvisioner.ts`, validate that `userName` equals the primary email, case-insensitively, and refuse with a SCIM `400` `invalidValue` error that changes nothing (FR-014; data-model.md, `User.email`). When no type is given, the first listed address is primary (FR-039). Use `User.email` as the account email
- [ ] T041 [US1] Create `server/presenters/scimUser.ts` *(new, not in plan.md)* for the SCIM User representation: `id` (Outline ID), `externalId` (`User.directoryId`, FR-020), `userName`, `name`, `title`, `emails`, `active` (false while suspended), `meta` and the Outline extension `role` (contracts/scim-v2.yaml)
- [ ] T042 [US1] Create `server/routes/scim/users.ts` with `POST /Users` (`201` with `Location`), `GET /Users/{id}` and `GET /Users` (filter via `schema.ts`, `startIndex`, `count`, `attributes`), limited to the connected team for now. Routes are thin and call the provisioner and presenter. A conflict is returned as a retryable `409` (contracts/scim-v2.yaml, `createUser`, `getUser`, `listUsers`)
- [ ] T043 [US1] Add `directoryManaged` and `title` to `server/presenters/user.ts` so that the UI reads these values from the presenter rather than inferring them (FR-024; data-model.md, derived values)
- [ ] T044 [US1] Append create-user cases to `server/routes/scim/scim.test.ts`: an Okta-shaped create with `password` ignored, a OneLogin email without a type treated as primary (FR-039), unknown attributes ignored (FR-005), a `userName` that does not match the primary email refused with nothing changed (FR-014), a differently cased existing email linked with no second account (FR-013), and two simultaneous creates that yield exactly one account (reload from the database)
- [ ] T045 [P] [US1] Create `server/commands/directory/directoryPersonProvisioner.test.ts`: link versus create, the welcome email is scheduled after commit and not inside the transaction, a welcome scheduling failure does not fail the request, default role `member` is applied, and persisted columns are verified by reloading the model

**Checkpoint**: User Story 1 is functional and testable independently. A new IdP person gets an account and a working **Get started** link.

---

## Phase 4: User Story 2 - Leavers Lose All Access in One Step (Priority: P1)

**Goal**: Deactivating, unassigning or deleting a person suspends the account in the connected workspace and its company workspaces, attributed to the directory. Sessions and collaboration connections end at once. Reactivation restores only directory suspensions.

**Independent Test**: Deactivate a provisioned person with `PATCH /scim/v2/Users/{id}` (`active: false`). Confirm an open session and an open editing connection both stop, the account reads **Suspended by <IdP>** with a time, and the same person in a second company workspace is suspended. Then reactivate with `active: true` and confirm sign-in works again.

**Dependency note**: The independent test uses a person created by User Story 1. It can alternatively be seeded directly in the database.

### Implementation for User Story 2

- [ ] T046 [US2] Create `server/commands/directory/directoryPersonSuspender.ts` with suspend and reactivate. Suspension runs in one transaction: `suspendedAt` set, `User.suspendedByDirectory = true`, `suspendedById = null` (data-model.md, `User.suspendedByDirectory` and the state transitions). Reactivation applies only when `suspendedByDirectory` is true, so admin suspensions are never overridden (data-model.md, state transitions). After commit, emit `users.suspend` with `data.source = "directory"` so the existing collaboration and WebSocket processors act (FR-019; research.md §10). Record the audit event (FR-052). Group memberships are left unchanged (spec.md, Assumptions)
- [ ] T047 [US2] In `server/commands/directory/directoryPersonSuspender.ts`, propagate suspension and reactivation to the company workspace set: the other teams sharing at least one `TeamDomain.name` with the connected team (research.md §16), matching accounts by case-insensitive email. Those accounts are suspended with `User.suspendedByDirectory = true` but not linked to the connection or assigned roles (FR-027, FR-035)
- [ ] T048 [US2] In `server/models/User.ts`, make `checkRoleChange` accept a `directorySource: true` option that skips the last-active-admin guard only for a directory suspension that sets `User.suspendedByDirectory` (research.md §11, conflict C1). Only the suspender passes the option, so admin paths keep the guard
- [ ] T049 [P] [US2] Create `server/commands/directory/directoryPersonSuspender.test.ts`: attribution to the directory with `suspendedById` null, group memberships unchanged, directory reactivation refused for admin suspensions, company accounts suspended, suspending the only active admin succeeds through `directorySource`, `users.suspend` emitted with `source` `directory`, and an open session refused on its next request by `getUserForJWT` in `server/utils/jwt.ts`. Reload every model from the database
- [ ] T050 [US2] In `server/routes/scim/schema.ts`, coerce text booleans for `active` (`"false"` and `"true"`) to booleans (FR-037; edge case), and normalize Entra ID update operations with and without an explicit `path`, and with an object value containing the attributes to change (FR-038)
- [ ] T051 [US2] In `server/routes/scim/users.ts`, add `PATCH /Users/{id}` for `active` true or false, delegating to the suspender or reactivation (FR-017). Setting `active` to `false`, unassigning or deleting suspends, and setting `active` to `true` reactivates a directory-suspended account
- [ ] T052 [US2] In `server/routes/scim/users.ts`, add `PUT /Users/{id}` as a full replacement that accepts deactivation expressed as `active: false` (JumpCloud, FR-040), and `DELETE /Users/{id}`, which suspends and returns `204`, never deleting the account or its content (FR-004; contracts/scim-v2.yaml, `replaceUser`, `deleteUser`)
- [ ] T053 [US2] In `server/presenters/user.ts`, add the suspension label `Suspended by <IdP>` with the suspension time when `User.suspendedByDirectory` is true. The `<IdP>` name comes from `DirectoryConnection.idpType` (FR-018; data-model.md, derived values). `active` in `server/presenters/scimUser.ts` reflects suspension
- [ ] T054 [US2] In `server/routes/api/directorySync/directorySync.ts`, add a `noActiveAdmin` warning to `directorySync.info` when the workspace has no active admin after a directory suspension. Compute it with the same count query the last-admin guard uses (edge case; research.md §11)
- [ ] T055 [US2] Append leaver cases to `server/routes/scim/scim.test.ts`: `PATCH` with `active: false` then `true`, `PUT` with `active: false` (JumpCloud), `DELETE` returns `204` and suspends rather than deletes, Okta text `"false"`, and an Entra ID update with no path

**Checkpoint**: User Stories 1 and 2 both work. Leavers lose access within the SCIM request and the existing session and collaboration processors act on the directory suspension event.

---

## Phase 5: User Story 3 - Roles and Groups Come From the Directory (Priority: P2)

**Goal**: Admins set a default role and ordered group-to-role mapping rules. Directory group pushes become workspace groups and memberships. Directory-managed people and groups are read-only in Settings.

**Independent Test**: Set `roleMappings` mapping `Outline-Admins` to `admin` via `directorySync.update`. Push a group with a provisioned person as a member, and confirm the person becomes `admin` within a minute. Then confirm the name, email and role controls for that person are read-only with **Managed by** shown, and that renaming the directory group in Outline is refused.

### Implementation for User Story 3

- [ ] T056 [US3] In `server/routes/api/directorySync/directorySync.ts` and `schema.ts`, add `directorySync.update` for `defaultRole` (default `member`, data-model.md `DirectoryConnection.defaultRole`) and `roleMappings`: an ordered list of at most 50 entries, each with a `groupName` of 1 to 255 characters after trimming and a `role` from the four `UserRole` values (data-model.md, `DirectoryConnection.roleMappings`). Replace the whole value rather than mutating it (AGENTS.md). Record `directorySync.update` with the acting user (FR-052). After commit, queue re-evaluation (FR-023)
- [ ] T057 [US3] Create `server/commands/directory/directoryRoleReevaluator.ts`, which re-evaluates the role of every directory-managed user in the connected team in batches of 500. It recomputes each role with `resolveDirectoryRole` from current group memberships, and applies changes through `checkRoleChange` so that demoting the last active admin is refused (research.md §12). It completes within one minute for 9,000 people (FR-023; research.md §9). Add JSDoc
- [ ] T058 [US3] Create `server/queues/tasks/DirectoryRoleReevaluationTask.ts` as a task that wraps the reevaluator. It is queued after commit from `directorySync.update` and from directory group membership changes (research.md §9, conflict C7), and is registered the same way as the other tasks
- [ ] T059 [P] [US3] Create `server/queues/tasks/DirectoryRoleReevaluationTask.test.ts`: batches of 500, only directory-managed users are touched, a demotion of the last admin is refused and recorded, and the persisted roles are verified by reloading
- [ ] T060 [US3] Create `server/commands/directory/directoryGroupSyncer.ts` for directory group create, replace, patch and delete. The group's `name` is the display name truncated to 255 characters (FR-042; data-model.md, Directory group). Set `Group.directoryConnectionId` and `Group.directoryId`. Apply membership in one transaction in batches of 200 with one response for the whole change (FR-041; data-model.md, Directory group validation). Resolve members with `User.directoryId` in the connection. Members with no matching account are skipped and do not fail the request (FR-005; decision recorded in the notes below). Queue role re-evaluation after commit (research.md §9). `DELETE` removes the group and its memberships (decision recorded in the notes below)
- [ ] T061 [US3] Create `server/routes/scim/groups.ts` with `POST /Groups`, `GET /Groups/{id}`, `GET /Groups` (with `displayName eq` filtering, FR-002), `PUT`, `PATCH` and `DELETE` (contracts/scim-v2.yaml, `createGroup`, `getGroup`, `listGroups`, `replaceGroup`, `patchGroup`, `deleteGroup`). Routes are thin and delegate to `directoryGroupSyncer.ts`
- [ ] T062 [US3] In `server/commands/directory/directoryPersonProvisioner.ts`, apply the explicit role from the Outline extension attribute `urn:ietf:params:scim:schemas:extension:outline:2.0:User` first (FR-021). An invalid role is refused with `400`. A SCIM role change that would leave no active admin is refused with `409` (research.md §12)
- [ ] T063 [US3] In `server/policies/group.ts` and `server/routes/api/groups/groups.ts`, refuse rename and membership edits for groups with `Group.directoryConnectionId` set (FR-026; US3 scenario 7). In `server/presenters/group.ts`, add `directoryManaged` and the managed-by label
- [ ] T064 [P] [US3] Append group and role cases to `server/routes/scim/scim.test.ts`: a group push gives the highest mapped role (US3 scenario 2), an explicit extension role beats mapping (scenario 3), a group with more than 200 members applies in one response, `displayName` longer than 255 characters is truncated, and a demotion of the last admin returns `409`
- [ ] T065 [P] [US3] Append directory group guards to `server/routes/api/groups/groups.test.ts`: rename and member edits on a directory group are refused, and non-directory groups behave as before
- [ ] T066 [US3] Create the role settings UI in `app/scenes/Settings/components/DirectorySyncRoles.tsx`: a default role select (`member` by default) and an ordered list of group-to-role rules, saved through `directorySync.update` via `DirectoryConnectionStore` (FR-022)
- [ ] T067 [US3] In `app/scenes/Settings/Users.tsx`, show name, email and role of directory-managed people as read-only, with **Managed by** and the IdP name on the role control, driven by the presenter's `directoryManaged` (FR-024; US3 scenario 5)
- [ ] T068 [US3] In `app/scenes/Settings/GroupMembers.tsx`, `app/scenes/Settings/Groups.tsx` and `app/scenes/Settings/components/GroupsTable.tsx`, show directory groups with a managed label and make rename and membership controls read-only (FR-026)
- [ ] T069 [P] [US3] Create `app/scenes/Settings/DirectorySyncRoles.test.tsx`: the default role and mapping save through the store, and directory-managed people render read-only with the managed label

**Checkpoint**: User Story 3 works. Roles and groups come from the directory and are read-only in Settings.

---

## Phase 6: User Story 4 - IT Helpdesk Runs the Connection Without Admin Rights (Priority: P2)

**Goal**: A member granted "Manage directory sync" can rotate tokens, edit roles and mappings and read the log, without access to other admin settings. Removing the grant takes effect on the next request.

**Independent Test**: As an admin, grant "Manage directory sync" to a member. As that member, open Directory sync, rotate the token and edit a mapping, and confirm that billing and security settings are denied. Remove the grant and confirm the member's next request to Directory sync is denied with their role unchanged.

### Implementation for User Story 4

- [ ] T070 [US4] In `server/policies/user.ts`, add `manageDirectorySync`. It is allowed for admins, and for members with `User.canManageDirectorySync` set who are not guests in the same team (research.md §17). The flag is read on each request, so removal is immediate (FR-051)
- [ ] T071 [US4] In `server/policies/directoryConnection.ts`, keep create and delete admin-only (FR-049). Allow update, rotate, logs, logs export, handover list and handover reassign for `manageDirectorySync` (FR-050)
- [ ] T072 [US4] In `server/routes/api/directorySync/directorySync.ts`, route every action through its policy. Add `directorySync.rotateToken`, which returns a new token once and keeps the previous one valid for one hour (FR-010; data-model.md, `DirectoryConnection.previousTokenExpiresAt`). Record `directorySync.tokenRotate` with the acting user (FR-052)
- [ ] T073 [US4] In `server/routes/api/users/users.ts` and `schema.ts`, let admins set `User.canManageDirectorySync` through `users.update` (FR-049). Members with the permission cannot change their own role (FR-050). Expose `canManageDirectorySync` in `server/presenters/user.ts`
- [ ] T074 [US4] Show Directory sync in the Settings navigation and route for `manageDirectorySync` users only, and keep other admin settings admin-only (`app/routes/`). In `app/scenes/Settings/Users.tsx`, add the **Manage directory sync** toggle for admins
- [ ] T075 [P] [US4] Append helpdesk cases to `server/routes/api/directorySync/directorySync.test.ts`: the helpdesk member can rotate, update and read logs; create and delete are denied; a guest is denied; removing the grant takes effect on the next request; and the member's own role is unchanged
- [ ] T076 [P] [US4] Create `server/policies/directoryConnection.test.ts` covering the ability matrix for admin, helpdesk member, plain member and guest (SC-005)
- [ ] T077 [P] [US4] Append scene-gating tests to `app/scenes/Settings/DirectorySync.test.tsx`: a helpdesk member sees Directory sync and not other admin settings, and a plain member sees neither

**Checkpoint**: User Story 4 works. Separation of duties holds and permission removal takes effect at once.

---

## Phase 7: User Story 5 - Troubleshoot a Failed Sync From the Sync Log (Priority: P2)

**Goal**: Admins and directory managers can filter the SCIM sync log by status, method, resource type, and email or identifier, inspect exact requests and responses, and download the filtered entries as JSON. Entries are removed after 30 days.

**Independent Test**: Send several SCIM requests, including one that fails. Filter to `4xx-5xx`, then by the person's email. Confirm the failing entry shows the exact headers, body and response, with the bearer token masked, and that the downloaded file contains only the filtered entries in the on-screen structure.

### Implementation for User Story 5

- [ ] T078 [US5] In `server/routes/api/directorySync/directorySync.ts` and `schema.ts`, add `directorySync.logs`. Filters: `DirectorySyncLog.status` (exact code or the `4xx-5xx` class), `DirectorySyncLog.method`, `DirectorySyncLog.resourceType`, and an email or external identifier matched anywhere in the request (`DirectorySyncLog.email`, `DirectorySyncLog.externalId`, and `DirectorySyncLog.requestBody` through the trigram index). Paging has a bounded page size. The policy is `manageDirectorySync` (FR-044)
- [ ] T079 [US5] In the same file, add `directorySync.logsExport`. It uses the same filter builder and returns JSON with exactly the filtered entries in the on-screen structure (FR-045), capped at a server-side maximum row count (AGENTS.md limit rule)
- [ ] T080 [US5] Create `server/presenters/directorySyncLog.ts` for the log representation: time, `DirectorySyncLog.method`, `DirectorySyncLog.path`, `DirectorySyncLog.status`, `DirectorySyncLog.durationMs`, `DirectorySyncLog.requestHeaders` with `Authorization` masked, request and response bodies, and `DirectorySyncLog.bodyTruncated` (FR-043, FR-048; data-model.md, `DirectorySyncLog.*`)
- [ ] T081 [US5] Create `server/queues/tasks/CleanupOldDirectorySyncLogsTask.ts` as a `CronTask` (`server/queues/tasks/base/CronTask.ts`) that deletes `DirectorySyncLog` rows whose `createdAt` is more than 30 days old, in batches (FR-046; data-model.md, `DirectorySyncLog.createdAt`). Wire it through the existing `server/routes/api/cron` pattern
- [ ] T082 [P] [US5] Create `server/queues/tasks/CleanupOldDirectorySyncLogsTask.test.ts`: rows older than 30 days are removed, newer rows are kept, and the result is verified by reloading
- [ ] T083 [P] [US5] Append log filter and export cases to `server/routes/api/directorySync/directorySync.test.ts`: status class `4xx-5xx`, email matched anywhere in the request, identifier matched in the body, and the export contains exactly the filtered entries
- [ ] T084 [US5] Create `app/scenes/Settings/components/DirectorySyncLog.tsx` with filters for status (including `4xx-5xx`), method, resource type and email or identifier, a paged table, an entry detail view with headers and both bodies, and a **Download** action that produces the JSON of the filtered entries (FR-043 to FR-045). Add it to `app/scenes/Settings/DirectorySync.tsx`
- [ ] T085 [P] [US5] Create `app/scenes/Settings/components/DirectorySyncLog.test.tsx`: filter parameters are sent to the server, and the downloaded file has the filtered entries in the on-screen structure

**Checkpoint**: User Story 5 works. A directory manager can diagnose a failed request from the log alone.

---

## Phase 8: User Story 6 - Changing a Person's Email or Profile (Priority: P3)

**Goal**: Name, title, photo and email changes apply at once, to the connected account and to the same person's company accounts. An email change sends a sign-in message to the new address. An email already used in the workspace is refused. Identifiers from any company workspace are accepted.

**Independent Test**: Change a provisioned person's email with `PATCH /scim/v2/Users/{id}`. Confirm the new address is stored, the old one no longer signs in, and a "Your Outline sign-in email changed" message arrives with a working **Get started** link. Then try an email that another account in the workspace already uses and confirm the `409` response with nothing changed.

### Implementation for User Story 6

- [ ] T086 [US6] In `server/commands/directory/directoryPersonProvisioner.ts`, add the update path. Update name and `User.title`. Import the photo through `server/queues/tasks/UploadUserAvatarTask.ts`, scheduled after commit, the same way SSO avatars are imported (FR-015). Change `User.email` immediately, with a case-insensitive uniqueness check in the workspace. A collision returns a SCIM `409` with a `detail` the IdP can show, and nothing changes (FR-016; US6 scenario 4)
- [ ] T087 [US6] Create `server/emails/templates/DirectoryEmailChangedEmail.tsx` and export it from `server/emails/templates/index.ts`. Heading "Your Outline sign-in email changed", a **Get started** button with a fresh `directory-welcome` link, and a `beforeSend` that reloads the recipient and returns `false` when the account is missing or suspended (FR-030, FR-032)
- [ ] T088 [US6] In `server/commands/directory/directoryPersonProvisioner.ts`, after an email change, schedule `DirectoryEmailChangedEmail` to the new address through `afterCommit`. Make it non-fatal (FR-030; research.md §15)
- [ ] T089 [US6] In `server/commands/directory/directoryPersonProvisioner.ts`, propagate name, email, title and photo to the same person's accounts in the company workspace set, matched by the previous normalized email (FR-035; US6 scenario 3; research.md §16)
- [ ] T090 [US6] In `server/routes/scim/users.ts`, let `GET`, `PUT` and `PATCH` on `/Users/{id}` accept an account ID from any company workspace (FR-036). Let a `userName` lookup search the connected team first, then the company workspaces, and return the first match (spec.md edge cases). The resolver lives in `server/commands/directory/directoryPersonProvisioner.ts`
- [ ] T091 [P] [US6] Create `server/emails/templates/DirectoryEmailChangedEmail.test.ts`: `beforeSend` returns `false` for a suspended or missing recipient, and the mailer is not called
- [ ] T092 [US6] Append profile and email change cases to `server/routes/scim/scim.test.ts`: a collision returns `409` and changes nothing (reload the account), the old address no longer signs in, a company account identifier is accepted, and a company-wide profile change reaches the other workspace's account
- [ ] T093 [US6] Append company propagation and collision unit cases to `server/commands/directory/directoryPersonProvisioner.test.ts`

**Checkpoint**: User Story 6 works. Email and profile changes apply everywhere in the company, with a sign-in message on email change.

---

## Phase 9: User Story 7 - Handover of Integrations Created by a Departing Person (Priority: P3)

**Goal**: API keys and app authorizations of a directory-deactivated person keep working for 14 days. Admins get a daily email listing them, with a **Reassign** action. Session tokens are refused at once.

**Independent Test**: Deactivate a person who owns an API key and an app authorization. Confirm both still succeed within 14 days, that the daily digest lists them with a **Reassign** action, and that a reassignment keeps the key working under its new owner. Confirm that after 14 days both are refused like any suspended person's credentials.

### Implementation for User Story 7

- [ ] T094 [US7] In `server/middlewares/authentication.ts`, allow an API key or OAuth access token whose owner has `User.suspendedByDirectory` true and `suspendedAt` within 14 days (FR-033; research.md §13; data-model.md, Handover window). Session JWTs stay refused. After the window, refuse with the same `UserSuspendedError` used for any suspended person
- [ ] T095 [US7] In `server/queues/processors/UserSuspendedProcessor.ts`, keep `OAuthAuthentication` rows when the suspension has `data.source` `directory`. Deletion happens when the window ends (research.md §13, conflict C2)
- [ ] T096 [US7] Create `server/queues/tasks/CleanupDirectoryHandoverCredentialsTask.ts` as a daily `CronTask`. It deletes `OAuthAuthentication` rows (`server/models/oauth/OAuthAuthentication.ts`) owned by directory-suspended users once their 14-day window has passed (research.md §13)
- [ ] T097 [US7] Create `server/commands/directory/directoryHandover.ts` *(new, not in plan.md)*. It lists the `ApiKey` and `OAuthAuthentication` rows in the handover window for a connection, and reassigns one to an active user in the same team, recording the event (FR-034; data-model.md, Handover window)
- [ ] T098 [US7] In `server/routes/api/directorySync/directorySync.ts` and `schema.ts`, add `directorySync.handoverList` and `directorySync.handoverReassign`. Both use the `manageDirectorySync` policy (decision recorded in the notes below)
- [ ] T099 [US7] Create `server/queues/tasks/DirectoryHandoverDigestTask.ts` as a daily `CronTask` that emails each connected team's admins the keys and authorizations in the window, each with a **Reassign** action (FR-034)
- [ ] T100 [US7] Create `server/emails/templates/DirectoryHandoverDigestEmail.tsx` *(new, not in plan.md)* and export it from `server/emails/templates/index.ts`. It lists each credential with a **Reassign** link to the handover section of Settings → Directory sync
- [ ] T101 [P] [US7] Create `app/scenes/Settings/components/DirectorySyncHandover.tsx` *(new, not in plan.md)*: a list of credentials in the window and a **Reassign** dialog that picks an active user. Add it to `app/scenes/Settings/DirectorySync.tsx`
- [ ] T102 [P] [US7] Create tests: append the 14-day window cases to `server/middlewares/authentication.test.ts` (within the window accepted, after it refused, session JWTs refused), `server/queues/processors/UserSuspendedProcessor.test.ts` (directory suspension keeps OAuth rows), `server/queues/tasks/CleanupDirectoryHandoverCredentialsTask.test.ts`, `server/queues/tasks/DirectoryHandoverDigestTask.test.ts`, and `server/commands/directory/directoryHandover.test.ts` (reassignment works, and an inactive target is refused)

**Checkpoint**: User Story 7 works. Integrations survive a departure for 14 days and admins can reassign them.

---

## Phase N: Polish & Cross-Cutting Concerns

**Purpose**: Metrics, sanitization, audit completeness, performance checks and end-to-end validation

- [ ] T103 Add the metrics required by FR-053 in `server/logging/` and use them from `server/middlewares/scimSyncLog.ts` and `server/commands/directory/directoryPersonSuspender.ts`: SCIM requests by status and IdP, response time, and the gauge for the time from deactivation request to suspension
- [ ] T104 Sanitize SCIM error logging in `server/routes/scim/index.ts` and `server/commands/directory/directoryPersonSuspender.ts`. Sanitize error extras as a whole object, filtering credential keys regardless of case, underscores or hyphens, and check nested credentials and self-returning `toJSON` (AGENTS.md)
- [ ] T105 Verify audit completeness (FR-052): every directory create, update, suspension, reactivation and group change emits an event with `data.source` `directory`, and every token generation, rotation and role setting change records the acting user. Add the missing assertions to `server/commands/directory/directoryConnectionManager.test.ts` and `server/commands/directory/directoryPersonSuspender.test.ts`
- [ ] T106 Run the performance checks from the spec (SC-007, FR-012, FR-023): 50 SCIM requests per second per token without slowdown for other workspace users, and re-evaluation of 9,000 people within one minute. Record the results in the completion report (`specs/001-directory-sync-scim/quickstart.md` lists the steps)
- [ ] T107 Run `specs/001-directory-sync-scim/quickstart.md` end to end with the `verify-outline` skill, including the SC-001 timing (median under 5 seconds, p99 under 60 seconds) for a deactivation to the first refused call, and capture the screenshots and database checks
- [ ] T108 Run the static checks on the changed files: `yarn tsc`, `yarn lint:changed`, `yarn format:check`, and the test runs listed in `specs/001-directory-sync-scim/quickstart.md` §14 (`server/commands/directory`, `server/routes/scim`, `server/routes/api/directorySync`, `server/middlewares/authentication.test.ts`, `app/scenes/Settings`)
- [ ] T109 Confirm repository rules across the change: no new Markdown files outside `specs/001-directory-sync-scim/`, no hand-added translation strings, JSDoc on every new exported function and class, named exports for new components and classes, and no `any` or unjustified type assertions (AGENTS.md)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories
- **User Stories (Phases 3 to 9)**: Each depends on Foundational
- **Polish (Final Phase)**: Depends on the user stories that are in scope

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. No story dependency
- **US2 (P1)**: Starts after Foundational. Its independent test uses a person created by US1 (or seeded directly). Shares `server/routes/scim/users.ts` and `server/presenters/user.ts` with US1, so merge in order
- **US3 (P2)**: Starts after Foundational. Its group push and role re-evaluation are independently testable. Shares `server/commands/directory/directoryPersonProvisioner.ts` with US1
- **US4 (P2)**: Starts after Foundational. Widens the policies that US3 and US5 use. Shares `server/routes/api/directorySync/directorySync.ts` with US3, US5 and US7
- **US5 (P2)**: Starts after Foundational. Independent of the others, except that the log filters depend on rows written by the Foundational sync log middleware
- **US6 (P3)**: Depends on US1 (the provisioner and welcome link) and US2 (the company propagation helper in `directoryPersonSuspender.ts`)
- **US7 (P3)**: Depends on US2 (suspension with `data.source` `directory`) and US4 (the `manageDirectorySync` policy for handover actions)

### Within Each User Story

- Tests written alongside the implementation; they must pass before the story is complete
- Models before commands, commands before routes, routes before UI
- Same-file tasks are sequential (no `[P]`)

---

## Parallel Example: User Story 1

```bash
# Tests and email template can be written in parallel with the JWT work, because they touch different files:
Task: "T035 Create server/routes/auth/directoryWelcome.test.ts"
Task: "T038 Create server/emails/templates/DirectoryWelcomeEmail.test.ts"
Task: "T045 Create server/commands/directory/directoryPersonProvisioner.test.ts"
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks everything)
3. Complete Phase 3: User Story 1 (joiners and welcome links)
4. Complete Phase 4: User Story 2 (leavers)
5. **STOP and VALIDATE**: run the joiner and leaver sections of quickstart.md

US1 alone delivers provisioning but not the leaver guarantee that most security reviews ask about, so the smallest release that is useful to customers is US1 with US2. Treat the two P1 stories together as the MVP.

### Incremental Delivery

1. Setup and Foundational: foundation ready
2. US1 and US2: joiners and leavers (MVP)
3. US3 and US4: roles, groups and helpdesk permission
4. US5: sync log for troubleshooting
5. US6 and US7: profile and email changes, handover
6. Polish: metrics, audit completeness, performance and end-to-end validation

---

## Notes

- `[P]` means different files and no dependency on an incomplete task. Shared-file tasks are sequential
- `[Story]` labels map each task to a spec user story for traceability
- Field citations point at data-model.md. Each constrained field in data-model.md is cited by at least one implementing task (see the coverage list below)
- Stop at any checkpoint to validate a story independently

### Generation decisions (for review)

1. **Tests included**: The spec does not require TDD, but plan.md and quickstart.md name colocated test files as deliverables and AGENTS.md requires tests for business logic. Test tasks are therefore included in each story.
2. **Constitution**: `.specify/memory/constitution.md` is still the unfilled template, so no constitutional gate was applied. AGENTS.md was used as the governing guidance, as plan.md does.
3. **Files not listed in plan.md** (added where the design needed them): `shared/types/directorySync.ts`, `server/presenters/scimUser.ts`, `server/commands/directory/directoryHandover.ts`, `server/emails/templates/DirectoryHandoverDigestEmail.tsx`, `app/scenes/Settings/components/DirectorySyncHandover.tsx`, and the test files `server/routes/scim/schema.test.ts`, `server/middlewares/scimRateLimit.test.ts`, `server/middlewares/scimSyncLog.test.ts`, `server/policies/directoryConnection.test.ts`.
4. **Paths corrected against the repository**: `TeamPreference` is in `shared/constants.ts`, not `shared/types/`. data-model.md's `LockHelper` may correspond to `server/utils/MutexLock.ts`; confirm in T007 and T008.
5. **Group membership batching**: Membership changes apply in batches of 200 (data-model.md, FR-041). Role re-evaluation runs in batches of 500 (research.md §9). Both are kept as written.
6. **Unknown group members**: Members with no matching directory account are skipped and the request succeeds (FR-005, so a provisioning job is not failed). The spec is silent on this.
7. **`DELETE /Groups/{id}`**: The spec says accounts and content are never deleted through SCIM (FR-004). Groups are not accounts or content, so deleting the group and its memberships is treated as allowed. Review this against FR-004.
8. **Handover permission**: The handover list and reassignment use `manageDirectorySync` rather than admin-only. FR-034 names admins as recipients of the digest, so review this if handover should be admin-only.
9. **Company propagation matching for email changes**: Accounts in company workspaces are matched by the previous normalized email, since they are not linked to the connection and carry no `directoryId`.

### Constrained field coverage (data-model.md)

| Entity.field | Implementing task(s) |
|---|---|
| `DirectoryConnection.teamId` | T004, T009 |
| `DirectoryConnection.idpType` | T002, T004, T009, T015, T028 |
| `DirectoryConnection.enabled` | T004, T015, T019 |
| `DirectoryConnection.tokenHash` | T004, T015, T016, T019 |
| `DirectoryConnection.previousTokenHash` | T004, T015, T019 |
| `DirectoryConnection.previousTokenExpiresAt` | T004, T015, T019, T072 |
| `DirectoryConnection.defaultRole` | T004, T013, T039, T056 |
| `DirectoryConnection.roleMappings` | T004, T009, T013, T056 |
| `DirectoryConnection.lastRequestAt` | T004, T019 |
| `DirectoryConnection.createdById` | T004, T027 |
| `DirectorySyncLog.connectionId` | T005, T010 |
| `DirectorySyncLog.teamId` | T005, T010 |
| `DirectorySyncLog.method` | T010, T022, T078 |
| `DirectorySyncLog.path` | T005, T010, T080 |
| `DirectorySyncLog.resourceType` | T010, T078 |
| `DirectorySyncLog.status` | T005, T078 |
| `DirectorySyncLog.durationMs` | T005, T010, T080 |
| `DirectorySyncLog.requestHeaders` | T005, T022, T080 |
| `DirectorySyncLog.requestBody` | T005, T008, T022, T078 |
| `DirectorySyncLog.responseBody` | T005, T010, T022 |
| `DirectorySyncLog.bodyTruncated` | T010, T022, T080 |
| `DirectorySyncLog.email` | T005, T022, T078 |
| `DirectorySyncLog.externalId` | T005, T022, T078 |
| `DirectorySyncLog.createdAt` | T005, T081 |
| `User.directoryConnectionId` | T006, T011, T039 |
| `User.directoryId` | T006, T007, T011, T039, T041 |
| `User.suspendedByDirectory` | T006, T011, T046, T048, T094 |
| `User.title` | T006, T011, T039, T086 |
| `User.canManageDirectorySync` | T006, T011, T070, T073 |
| `User.email` | T040, T086 |
| `Group.directoryConnectionId` | T006, T012, T060, T063 |
| `Group.directoryId` | T006, T007, T012, T060 |
| `Group.name` | T060 |
