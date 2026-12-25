# Tasks: Directory Sync (SCIM 2.0 Provisioning)

**Input**: Design documents from `/specs/001-directory-sync-scim/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (scim-v2.md, directory-api.md), quickstart.md

**Tests**: Not generated. spec.md does not request tests and no TDD approach was requested. Verification is covered by the end-to-end task in the Polish phase and by the quickstart.md scenarios. See "Decisions Made During Task Generation".

**Organization**: Tasks are grouped by user story (spec.md priorities P1, P1, P2, P2, P3) so each story can be implemented and checked independently. Phase 2 (Foundational) blocks all stories.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: Which user story the task belongs to (US1 to US5)
- Paths are repository-relative. Where a file already exists it is marked "update"; otherwise it is created.
- Constrained fields cite `data-model.md` as `Entity.field`.

## Path Conventions

- Server code: `server/` (commands, models, routes, policies, queues, middlewares, presenters, emails)
- Web client: `app/` (scenes, stores, models)
- Shared types: `shared/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration switch, shared types and validation limits used by every later phase

- [X] T001 Add the `DIRECTORY_SYNC_ENABLED` environment setting (boolean, default true) to `server/env.ts`, and document it next to the other self-hosted settings in the environment sample file if the repository keeps one (FR-049)
- [X] T002 [P] Create `server/utils/directoryFeature.ts` exporting `isDirectorySyncAvailable(team)`, which returns the self-hosted switch result on self-hosted installs, and a cloud seam that returns false except for design-partner teams behind the feature flag (research R9, FR-042, FR-048). Also export the constant `DIRECTORY_HANDOVER_DAYS = 14` used by the authentication carve-out (research R6)
- [X] T003 [P] Create `shared/types/directory.ts` with the directory DTOs: role mapping entries (role typed with `UserRole` from `shared/types/auth.ts`, per `data-model.md` `DirectoryRoleMapping.role`), connection info, overview counts, and log filter types (status exact code or `4xx`/`5xx` class, method, resource type, query, cursor) per `data-model.md` `DirectorySyncLog.method` and `DirectorySyncLog.resourceType`
- [X] T004 [P] Add directory limits to `shared/validations.ts`: provider name length 1 to 255 per `data-model.md` `DirectoryConnection.providerName`; role mapping group name length 1 to 255 per `data-model.md` `DirectoryRoleMapping.groupName`; group name maximum of 255 per `data-model.md` `Group.name`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, token handling, SCIM router skeleton, authentication, sync logging and the welcome-link token. No user story can be completed without these.

**CRITICAL**: No user story work can begin until this phase is complete.

### Migrations (in order; migration 5 is the only one outside a transaction)

- [X] T005 Generate migration `create-directory-connections` with `yarn db:create-migration --name=create-directory-connections` and fill it in `server/migrations/`: table `directory_connections` with every column of `data-model.md` `DirectoryConnection` (including `DirectoryConnection.defaultRole` enum defaulting to member, `DirectoryConnection.tokenHash`, `DirectoryConnection.previousTokenHash`, `DirectoryConnection.previousTokenExpiresAt`, `DirectoryConnection.tokenPrefix`, `DirectoryConnection.lastRequestAt`, `data-model.md` `DirectoryConnection.revokedAt`, `data-model.md` `DirectoryConnection.createdById`), a partial unique index on `teamId` where `data-model.md` `DirectoryConnection.revokedAt` is null, and indexes on `tokenHash` and `previousTokenHash`. Transactional
- [X] T006 Generate migration `create-directory-role-mappings` in `server/migrations/`: table `directory_role_mappings` per `data-model.md` `DirectoryRoleMapping.groupName` and `DirectoryRoleMapping.role`, `connectionId` foreign key with `ON DELETE CASCADE`, and a unique index on `(connectionId, groupName)`. Depends on T005
- [X] T007 Generate migration `create-directory-sync-logs` in `server/migrations/`: table `directory_sync_logs` per `data-model.md` `DirectorySyncLog` (`method` varchar 10, `path` varchar 1024, `status` smallint, `durationMs` integer, `resourceType` enum, `email` and `externalId` varchar 255, `requestBody` and `responseBody` text, `meta` jsonb default `{}`, `createdAt`), `teamId` foreign key with `ON DELETE CASCADE`, and the four indexes `(teamId, createdAt DESC)`, `(teamId, status)`, `(teamId, email)`, `(teamId, externalId)`. Depends on T005
- [X] T008 Generate migration `add-directory-columns-to-users-and-groups` in `server/migrations/`: nullable `directoryConnectionId` (foreign key to `directory_connections.id`, `ON DELETE SET NULL`) and `directoryExternalId` varchar 255 on `users` per `data-model.md` `data-model.md` `User.directoryConnectionId` and `data-model.md` `User.directoryExternalId`, and the same two columns on `groups` per `data-model.md` `data-model.md` `Group.directoryConnectionId` and `data-model.md` `Group.directoryExternalId`. Add partial unique indexes on `(directoryConnectionId, directoryExternalId) WHERE directoryExternalId IS NOT NULL` for both tables. Depends on T005
- [X] T009 Generate migration `add-users-team-lower-email-index` in its own file in `server/migrations/`, with `CREATE INDEX CONCURRENTLY users_team_lower_email ON users ("teamId", lower(email))`. It must not run inside a transaction; copy the non-transactional pattern of an existing `CONCURRENTLY` migration such as `server/migrations/20261010120001-add-oauth-client-id-indexes.js`. Before adding any partial clause, read `server/models/User.ts` to confirm whether users are paranoid, as data-model.md "Migrations" row 5 requires. Serves `data-model.md` `User.email` matching (research R7)

### Models

- [X] T010 [P] Create `server/models/DirectoryConnection.ts` (extends `IdModel`) per `data-model.md` `DirectoryConnection`: associations to `Team` and to the creating `User`; `providerName` limited to 1 to 255 characters per `data-model.md` `DirectoryConnection.providerName`; `defaultRole` enum with default member per `data-model.md` `DirectoryConnection.defaultRole`. Named export with JSDoc
- [X] T011 [P] Create `server/models/DirectoryRoleMapping.ts` per `data-model.md` `DirectoryRoleMapping`: `groupName` is 1 to 255 characters, trimmed, compared case-sensitively per `data-model.md` `DirectoryRoleMapping.groupName`; `role` enum per `data-model.md` `DirectoryRoleMapping.role`; association to `DirectoryConnection`
- [X] T012 [P] Create `server/models/DirectorySyncLog.ts` per `data-model.md` `DirectorySyncLog`: enum `resourceType` per `data-model.md` `DirectorySyncLog.resourceType`; `method` per `data-model.md` `DirectorySyncLog.method`; `path` per `data-model.md` `DirectorySyncLog.path`; `status` per `data-model.md` `DirectorySyncLog.status`; `email` and `externalId` per `data-model.md` `DirectorySyncLog.email` and `data-model.md` `DirectorySyncLog.externalId`; `meta` per `data-model.md` `DirectorySyncLog.meta`
- [X] T013 Update `server/models/User.ts`: add `directoryConnectionId` and `directoryExternalId` per `data-model.md` `data-model.md` `User.directoryConnectionId` and `data-model.md` `User.directoryExternalId`; add association to `DirectoryConnection`; add an `isDirectoryManaged` getter (true when `directoryConnectionId` is set); add an `isDirectoryManager` getter that reads the existing `UserFlag` enum for the "Manage directory sync" grant (research R11, stored in the existing `flags` JSON, no new column). Email comparisons elsewhere stay case-insensitive per `data-model.md` `User.email`
- [X] T014 Update `server/models/Group.ts`: add `directoryConnectionId` and `directoryExternalId` per `data-model.md` `data-model.md` `Group.directoryConnectionId` and `data-model.md` `Group.directoryExternalId`, with an association to `DirectoryConnection`; add an `isDirectoryManaged` getter
- [X] T015 Register the three new models (`DirectoryConnection`, `DirectoryRoleMapping`, `DirectorySyncLog`) with the same Sequelize model registry the existing models use

### Token and connection lifecycle

- [X] T016 [P] Create `server/models/helpers/DirectoryTokenHelper.ts` (research R2): generate tokens as `ol_scim_` followed by 40 random base62 characters using a cryptographic random source; compute the SHA-256 hex hash stored in `DirectoryConnection.tokenHash` per `data-model.md` `DirectoryConnection.tokenHash`; derive `DirectoryConnection.tokenPrefix` (per `data-model.md` `DirectoryConnection.tokenPrefix`, 16 characters maximum); and match an incoming token against the current hash, or against `DirectoryConnection.previousTokenHash` only while `DirectoryConnection.previousTokenExpiresAt` is in the future (per `data-model.md` `DirectoryConnection.previousTokenHash` and `data-model.md` `DirectoryConnection.previousTokenExpiresAt`)
- [X] T017 Create `server/commands/directoryConnectionCreator.ts` with three functions, each in a transaction and with JSDoc: `create` (admin actor, checks `isDirectorySyncAvailable`, creates the row, and converts a violation of the partial unique index on `DirectoryConnection.teamId` where `revokedAt` is null into a `ValidationError`, per `data-model.md` `DirectoryConnection.teamId`); `rotate` (moves the current hash to `previousTokenHash` and sets `previousTokenExpiresAt` to now plus 1 hour, FR-038); `revoke` (sets `revokedAt`, clears both token hashes, clears `directoryConnectionId` and `directoryExternalId` on the team's users and groups so they become editable again, and leaves suspension state unchanged, FR-040). The plaintext token is returned only from `create` and `rotate`
- [X] T018 Add the `directory-welcome` token type to `server/utils/jwt.ts` (research R4): a sign helper that puts `type: "directory-welcome"`, the user `id`, `createdAt`, and `expiresAt` equal to `createdAt` plus 7 days in the payload, signed with `user.jwtSecret`; and a verify helper that requires that type, a UUID id, and an unexpired `expiresAt`. Extend `getUserForJWT` so it accepts `["session", "directory-welcome"]` as allowed types while keeping the existing suspended-user refusal (FR-024, FR-025, FR-026) _Note: the welcome route passes `["directory-welcome"]` to `getUserForJWT`, which already takes the allowed types, so the function itself did not change._
- [X] T019 Add a fixed-window rate limiter helper to `server/utils/RateLimiter.ts` that uses `Redis.ephemeralClient` with `INCR` and `EXPIRE` over 1-second windows per key, returns whether the request is allowed and the `Retry-After` seconds otherwise (research R3, FR-006)

### SCIM protocol layer

- [X] T020 Add `DirectorySyncError` classes to `server/errors.ts` (for example invalid filter, uniqueness, invalid value, not found, too many) and create `server/routes/scim/errors.ts` with a serializer that produces the SCIM error schema `urn:ietf:params:scim:api:messages:2.0:Error`, with `status` as a string and `scimType` where RFC 7644 defines one, and a user-friendly `detail` with no internal data (FR-007, contracts/scim-v2.md Errors)
- [X] T021 Create `server/middlewares/scimAuthentication.ts` (research R3): parse `Authorization: Bearer`, hash the token with `DirectoryTokenHelper`, load the connection with its team, refuse missing or unknown tokens with 401, refuse revoked connections and expired previous tokens with 401, apply the 50 requests per second limit from T019 per token hash with 429 and `Retry-After`, update `DirectoryConnection.lastRequestAt` per `data-model.md` `DirectoryConnection.lastRequestAt`, and place the connection and team on the Koa context state (FR-003, FR-006)
- [X] T022 Create `server/middlewares/scimSyncLog.ts`: an outermost middleware that writes one `DirectorySyncLog` row per request, including requests refused before a connection is found (with `connectionId` null). Record time, method, path, status, duration (`data-model.md` `DirectorySyncLog.durationMs`), resource type from the path (Users to User, Groups to Group, discovery paths to Discovery, otherwise Unknown), `email` and `externalId` extracted best-effort from the body, request headers with the `Authorization` value reduced to its prefix plus `***`, and the request and response bodies. Bodies over 64 KB are truncated with `meta.truncated` set to true, per `data-model.md` `data-model.md` `DirectorySyncLog.requestBody`, `data-model.md` `DirectorySyncLog.responseBody` and `data-model.md` `DirectorySyncLog.meta`. The write is best-effort: a failure is logged and never changes the response (research R13, FR-043)
- [X] T023 Create `server/routes/scim/schema.ts`: Zod request schemas for SCIM user and group bodies (accept `password` and ignore it; accept `active` as a boolean or the strings `"true"` and `"false"`; accept emails without a type and treat the first as primary when none is marked; accept PATCH operations with no `path` and a `value` object) and a filter parser that supports only the FR-002 filters and throws the invalid-filter error for anything else (FR-002, FR-005)
- [X] T024 Create `server/routes/scim/index.ts`: the SCIM router at `/api/scim/v2` with `application/scim+json; charset=utf-8` responses, request bodies accepted as `application/scim+json` or `application/json`, a 413 for bodies over the configured limit, the SCIM error handler from T020, and the middlewares from T021 and T022 in that order. Return 404 for every SCIM path when `isDirectorySyncAvailable` is false. Do not use `apiResponse`, the RPC body coalescer, or CSRF (research R1). Mount it in `server/routes/index.ts` before the `api` router _Note: the SCIM app is mounted in `server/services/web.ts` beside the `/api` mount, which is where the API sub-app is mounted._
- [X] T025 [P] Create `server/routes/scim/discovery.ts` (FR-001): `GET /ServiceProviderConfig` (patch supported, filter with `maxResults` 100, changePassword false, sort false, etag false, bulk false, auth scheme `oauthbearertoken`), `GET /ResourceTypes` and `GET /ResourceTypes/{id}` for User and Group, and `GET /Schemas` and `GET /Schemas/{id}` for core User, core Group and the Outline extension `urn:ietf:params:scim:schemas:extension:outline:2.0:User` with `role` (contracts/scim-v2.md Discovery)
- [X] T026 [P] Create `server/routes/scim/groups.ts` and `server/routes/scim/users.ts` as empty route modules that export their routers and are mounted by T024, so later phases can add handlers without touching the router composition

**Checkpoint**: Foundation ready. A bearer token can reach the SCIM router, every request is logged, discovery works, and the schema and migrations are in place. User story implementation can now begin.

---

## Phase 3: User Story 1 - Joiners Are Ready on Day One (Priority: P1) 🎯 MVP

**Goal**: An IdP-created person gets an account (or a linked existing account), the right role and profile, and a welcome email whose "Get started" link signs them in without a password.

**Independent Test**: Create a person with `POST /api/scim/v2/Users` using a mixed-case email that matches an existing SSO-created account. Confirm one account exists, it is linked and directory-managed, its role and profile are set, a welcome email arrives, and the welcome link signs the person in from two devices within 7 days.

### Implementation for User Story 1

- [X] T027 [US1] Create `server/commands/directoryUserProvisioner.ts` with a `createOrLink` function (research R7, FR-008, FR-009): find an account in the connected team where `lower(email)` equals `lower(:email)` per `data-model.md` `User.email`, using the index from T009. If found, link it by setting `directoryConnectionId` and `directoryExternalId` per `data-model.md` `data-model.md` `User.directoryConnectionId` and `data-model.md` `User.directoryExternalId`, and do not send a welcome email to an already active account. If not found, create the account with the resolved role. Run in one transaction. SCIM-supplied emails are treated as verified, which differs from `server/commands/userProvisioner.ts`; record this in the code's JSDoc
- [X] T028 [P] [US1] Create `server/commands/directoryRoleResolver.ts` with the explicit-role path only (FR-015 first rule, research R12): accept the `role` value from the Outline SCIM extension when it is one of the four `UserRole` values, otherwise fall back to `DirectoryConnection.defaultRole` per `data-model.md` `DirectoryConnection.defaultRole`. The mapping path is added in T066
- [X] T029 [US1] Add profile handling to `server/commands/directoryUserProvisioner.ts` (FR-010): set name, title and photo from the SCIM body. Import the photo with the same avatar import that SSO sign-in uses in `server/commands/userProvisioner.ts`, not a new one _Note: the `User` model has no title column, so the SCIM `title` is accepted but not stored._
- [X] T030 [P] [US1] Create `server/presenters/scimUser.ts` (named export, JSDoc): the SCIM User resource with `id` (Outline user id), `externalId`, `userName` (the email), `name` (`givenName`, `familyName`, `formatted`), `displayName`, `title`, `emails` (one primary work address), `photos`, `active`, `groups` (read-only), `meta` (`resourceType`, `created`, `lastModified`, `location`) and the Outline extension `role` (contracts/scim-v2.md Response resource)
- [X] T031 [US1] Implement `POST /Users` in `server/routes/scim/users.ts` (FR-023): validate with the schemas from T023, call `createOrLink` from T027, return 201 with the presenter output from T030. Mount the handler on the router from T026
- [X] T032 [US1] Implement `GET /Users/{id}` and `GET /Users` in `server/routes/scim/users.ts`: `{id}` resolves first as the Outline user id and then as `externalId`, scoped to the connected team (company workspaces come in T060). Unknown ids return 404. The list supports `filter` for `userName eq`, `externalId eq`, `emails[type eq "work" and value eq]` and `id eq`, plus `startIndex` (1-based), `count`, `attributes` and `excludedAttributes`. Any other filter returns 400 `invalidFilter` (FR-001, FR-002)
- [X] T033 [US1] Implement `PUT /Users/{id}` and `PATCH /Users/{id}` for profile and email changes in `server/routes/scim/users.ts` (FR-010, FR-011, FR-005): name, title and photo go through the profile handling in T029. A changed primary email updates `User.email` per `data-model.md` `User.email` immediately. If another account in the same team already has that email, return 409 with `scimType` `uniqueness` and change nothing. Account state (`active`) is handled in T045. Send the email change message after commit (T035)
- [X] T034 [P] [US1] Create `server/emails/templates/DirectoryWelcomeEmail.tsx`: a "Get started" button that links to the welcome route with the token from T018. Its `beforeSend` reloads the recipient and returns false when the user is missing or suspended (AGENTS.md email rule)
- [X] T035 [P] [US1] Create `server/emails/templates/DirectoryEmailChangedEmail.tsx` with the heading "Your Outline sign-in email changed", sent to the new address. Its `beforeSend` applies the same missing-or-suspended check as T034. Use US English full-sentence copy; do not add translation strings by hand
- [X] T036 [US1] Schedule the welcome email and the email change email after commit with non-fatal scheduling (AGENTS.md transaction rule), from the paths in T027 and T033, so a queue failure does not fail the committed provisioning request
- [X] T037 [P] [US1] Update `server/queues/processors/UserCreatedProcessor.ts` to skip the generic `WelcomeEmail` when the created user has `directoryConnectionId` set, so each provisioning sends exactly one message (research R16)
- [X] T038 [P] [US1] Update `server/queues/processors/UserUpdatedProcessor.ts` to skip the generic `EmailUpdatedEmail` when the user is directory-managed (research R16)
- [X] T039 [US1] Create the welcome sign-in route in the auth router under `server/routes/auth/` as `GET /auth/directory/welcome?token=` (FR-024, FR-025, FR-026, contracts/directory-api.md Web route). Verify the token with the helper from T018, load the user and check the signature with `user.jwtSecret`. Redirect to `/?notice=directory-link-expired` when the token is expired. Refuse suspended users and users whose connection is revoked, redirecting to `/?notice=user-suspended`. On success call `signIn` to set the session cookie and redirect to the team home page. Mount it behind `rateLimiter` and do not apply CSRF
- [X] T040 [US1] Add the `directory-link-expired` notice key to `server/middlewares/passport.ts`, next to the existing `/?notice=` handling (research R4). Then add the expired-link message and the normal sign-in methods to the app component that renders the existing notice keys (FR-026); find it by grep for an existing notice key such as `user-suspended` _Note: passport only redirects, so the notice key is handled by the app notice component (`app/scenes/Login/components/Notices.tsx`)._
- [X] T041 [US1] Wire the role resolver from T028 into the create path in `server/commands/directoryUserProvisioner.ts` so an explicit role from the IdP beats the default role for new and linked accounts (FR-015, acceptance scenarios 1 and 3 of User Story 1)

**Checkpoint**: User Story 1 is functional. A joiner is created or linked, receives one welcome email, and can sign in from the link within 7 days.

---

## Phase 4: User Story 2 - Leavers Are Out in One Step (Priority: P1)

**Goal**: IdP deactivation, unassignment or delete suspends the person in every company workspace, ends web sessions and live editing within 60 seconds, keeps API keys and app authorizations working for 14 days, and lists them in a daily admin digest.

**Independent Test**: Deactivate a test person who is signed in on two browsers, in live editing and with an API key. Confirm both sessions end, the account shows "Suspended by" the IdP, the API key still works, and it is refused after 14 days.

### Implementation for User Story 2

- [X] T042 [US2] Extract the suspension logic from the `users.suspend` route in `server/routes/api/users/users.ts` into a shared command `server/commands/userSuspender.ts` (named export, JSDoc). Keep the route's behavior unchanged. The command takes an optional directory source; for a directory source it sets `suspendedById` to null, and in the same transaction rotates `User.jwtSecret` to a new random value (research R5). It emits the existing `users.suspend` event so `CollaborationAuthorizationProcessor` ends live connections
- [X] T043 [US2] Add directory suspension and reactivation to `server/commands/directoryUserProvisioner.ts`: suspend through the command from T042 with the directory source, and reactivate by clearing `suspendedAt` and `suspendedById` for the directory-managed account (FR-012). Reactivation does not rotate `jwtSecret` again and sends the welcome email after commit through T036 (User Story 2 scenario 7). Map the last-admin `ValidationError` from `User.checkRoleChange` to a 409 SCIM response (research R5, decision D6)
- [X] T044 [US2] Implement `DELETE /Users/{id}` in `server/routes/scim/users.ts`: suspend the account through T043 and return 204. Never delete the account or its content (FR-004)
- [X] T045 [US2] Handle `active` in `PUT /Users/{id}` and `PATCH /Users/{id}` in `server/routes/scim/users.ts`: `active` false (boolean or string) in a PUT or PATCH suspends through T043, and `active` true reactivates. A PUT that carries a deactivation is a deactivation (edge case "PUT for every change"). A PATCH operation with no `path` and a `value` object is applied (FR-005, FR-012)
- [X] T046 [US2] Add a "Suspended by" label to `server/presenters/user.ts`: when `suspendedById` is null and `directoryConnectionId` is set, return "Suspended by <providerName>" using the connection's `DirectoryConnection.providerName` per `data-model.md` `DirectoryConnection.providerName` (FR-013, research R5). Also expose `active` in `server/presenters/scimUser.ts` as false when suspended
- [X] T047 [US2] Update `server/queues/processors/UserSuspendedProcessor.ts` to skip destroying `OAuthAuthentication` rows when the suspension came from Directory Sync, so app authorizations survive the handover window (research R6, FR-029). Other suspensions keep the existing behavior (FR-028)
- [X] T048 [US2] Update `server/middlewares/authentication.ts`: for API-key and OAuth bearer requests only, allow a suspended directory-managed user (`User.directoryConnectionId` set, per `data-model.md` `User.directoryConnectionId`) while `now` is before `suspendedAt` plus `DIRECTORY_HANDOVER_DAYS` from T002. After that window, throw the same `UserSuspendedError` as other suspended users (FR-029, FR-031). Session cookies and JWT sessions are never allowed in the window (FR-014)
- [X] T049 [P] [US2] Create `server/queues/tasks/CleanupDirectoryHandoverOAuthTask.ts` modeled on the existing `Cleanup*` tasks: a daily task that deletes `OAuthAuthentication` rows (`server/models/oauth/OAuthAuthentication.ts`) of directory-suspended users whose window has ended. It leaves API keys and content untouched (research R6). Register it with the same task registry the other cleanup tasks use
- [X] T050 [P] [US2] Create `server/utils/directoryPublicDomains.ts` with the fixed list of generic and public email domains from research R8 (gmail.com, googlemail.com, outlook.com, hotmail.com, live.com, msn.com, yahoo.com, icloud.com, me.com, aol.com, proton.me, protonmail.com, gmx.com, gmx.net, qq.com, 163.com, mail.ru, yandex.com, zoho.com) and an exported check function with JSDoc
- [X] T051 [US2] Create `server/commands/directoryCompanyWorkspaces.ts` (research R8, FR-032): return the teams that share at least one `TeamDomain` name with the connected team, excluding public domains from T050 and counting only domains the connected team owns through a verified domain. Cache the result per team for 5 minutes in `Redis.ephemeralClient`, and invalidate the cache where a team's domains change. A single-workspace installation returns an empty list
- [X] T052 [US2] Extend identifier resolution in `server/commands/directoryUserProvisioner.ts` (FR-034, FR-035): a `resolveUser` helper resolves `{id}` or `externalId` in the connected team first and then in the company workspaces from T051, and a `userName eq` lookup returns the first match in that order. Use it from `GET /Users/{id}`, `GET /Users` and every mutating operation in `server/routes/scim/users.ts`. Unknown identifiers return 404 (edge case "Unknown identifier across workspaces")
- [X] T053 [US2] Apply deactivation, reactivation, and changes to name, email, title and photo to the person's account in every company workspace in `server/commands/directoryUserProvisioner.ts` (FR-033). An email change that collides with an account in any company workspace returns 409 and changes nothing in any workspace _Note: company accounts are matched by their previous email and updated in place. They do not get `directoryConnectionId`, so the 14-day handover applies only to the connected workspace._
- [X] T054 [US2] Refuse SSO linking and sign-in for a suspended directory-managed person in `server/commands/userProvisioner.ts` without linking the SSO identity during that attempt (edge case "Deactivated person signs in through SSO")
- [X] T055 [P] [US2] Create the admin digest email `server/emails/templates/DirectoryHandoverDigestEmail.tsx`: lists the API keys and app authorizations still inside their handover window with a **Reassign** action for each. Its `beforeSend` reloads the recipient and returns false when the recipient is no longer an active admin (AGENTS.md email rule)
- [X] T056 [US2] Create `server/queues/tasks/DirectoryHandoverDigestTask.ts`: a daily task that, for each team with a connection, finds the API keys (`server/models/ApiKey.ts`) and app authorizations of directory-suspended users still inside the window, and sends the digest from T055 to each admin (FR-030). Register it with the task registry
- [X] T057 [US2] Create `directory.reassignCredential` in `server/routes/api/directory/directory.ts` with its Zod schema in `server/routes/api/directory/schema.ts` (contracts/directory-api.md, FR-030, research D5). No existing ownership-transfer path for API keys or app authorizations was found, because `server/routes/api/teams/teams.ts` only transfers team ownership, so this endpoint is added. Admin only. The target user must be an active member of the same team, and the credential must belong to a directory-suspended user inside the window, otherwise 400. Mount it under the `api` router

**Checkpoint**: User Story 2 is functional. Leavers lose web sessions and live editing, keep API keys and app authorizations for 14 days, appear in the admin digest, and are suspended across company workspaces.

---

## Phase 5: User Story 3 - Roles and Groups Come From the Directory (Priority: P2)

**Goal**: Roles come from the IdP (explicit role, then the highest mapped group role, then the default). Directory-managed people and groups are read-only in Outline, and group membership changes apply immediately.

**Independent Test**: Map an IdP group to admin, add a test person to it, and confirm the person becomes an admin. Confirm the member list refuses a manual role change for them, and that a directory group cannot be renamed.

### Implementation for User Story 3

- [X] T058 [US3] Extend `server/commands/directoryRoleResolver.ts` with the mapping path (FR-015 second rule, research R12): take the highest role among `DirectoryRoleMapping` rows whose `groupName` matches the display name or external id of a directory group the person belongs to, per `data-model.md` `DirectoryRoleMapping.groupName` and `DirectoryRoleMapping.role`. Order is admin, member, viewer, guest, using the `UserRoleHelper` ordering. Fall back to the default role when nothing matches
- [X] T059 [US3] Create `server/queues/tasks/DirectoryRoleReevaluationTask.ts` (research R12, FR-018): for a connection, re-resolve every directory-managed user (`User.directoryConnectionId`) in keyset batches. Lock each user row with `LOCK.NO_KEY_UPDATE` (role is a non-key update, AGENTS.md row-lock rule), skip users whose role did not change, apply changes through the existing role-change path so the last-admin guard runs, and record per-user errors in the sync log and continue
- [X] T060 [US3] Implement `directory.update` in `server/routes/api/directory/directory.ts` with its schema in `server/routes/api/directory/schema.ts` (contracts/directory-api.md): edit `DirectoryConnection.defaultRole` per `data-model.md` `DirectoryConnection.defaultRole`, and replace the whole role mapping list. Each `DirectoryRoleMapping.groupName` is 1 to 255 characters and unique within the request, and the unique `(connectionId, groupName)` index applies per `data-model.md` `DirectoryRoleMapping`. Admins may also change `providerName`. Enqueue T059 after commit (FR-017, FR-037)
- [X] T061 [US3] Create `server/commands/directoryGroupSyncer.ts` (research R14, FR-020, FR-021, FR-022): create a group with the IdP display name using the `Group.createWithCtx` pattern, truncating names over 255 characters to 255 per `data-model.md` `Group.name` and setting the truncation flag that the sync log records. Rename, and add, remove and replace members, through `GroupUser.findOrCreateWithCtx` and destroy with request context so per-item events fire. Up to 1,000 member changes apply in one transaction. Set `data-model.md` `Group.directoryConnectionId` and `data-model.md` `Group.directoryExternalId` per `data-model.md` `data-model.md` `Group.directoryConnectionId` and `data-model.md` `Group.directoryExternalId`. After a membership change, re-resolve the affected users' roles through T058
- [X] T062 [US3] Implement the SCIM group endpoints in `server/routes/scim/groups.ts` (contracts/scim-v2.md Groups): `GET /Groups/{id}` (by Outline id or `externalId`), `GET /Groups` with `displayName eq` and `id eq` filters and paging (other filters return 400 `invalidFilter`), `POST /Groups` (create and apply members), `PUT /Groups/{id}` (replace members), `PATCH /Groups/{id}` (add, remove and replace operations) and `DELETE /Groups/{id}` (removes the directory group only, and leaves member content untouched). All write paths go through T061
- [X] T063 [US3] Refuse rename and membership edits for directory groups in `server/policies/group.ts` (FR-021, research R10). Only the SCIM path, which uses the syncer, may change them
- [X] T064 [US3] Refuse name, email, role and suspension edits for directory-managed people in `server/policies/user.ts` (FR-019, SC-007, research R10). Keep the existing rules for everyone else
- [X] T065 [US3] Add a "Managed by" field to `server/presenters/user.ts` and `server/presenters/group.ts` that carries the connection's `DirectoryConnection.providerName` per `data-model.md` `DirectoryConnection.providerName`. Show it in the member list to admins and directory managers, and on profile pages to every member (spec Assumptions, open question 2)
- [X] T066 [P] [US3] Create `app/scenes/Settings/components/RoleMappingTable.tsx`: an editable table of group name and role rows, a select for the default role, and client-side limits that match T060 (1 to 255 characters, unique names)
- [X] T067 [P] [US3] Update `app/scenes/Settings/Users.tsx`: name, email and role controls become read-only for directory-managed people, with a "Managed by <providerName>" label (FR-019)
- [X] T068 [P] [US3] Update `app/scenes/Settings/Groups.tsx`: rename and member controls are read-only for directory groups, with a "Managed by" label
- [X] T069 [P] [US3] Add the "Managed by" label to the member profile component under `app/components/` (find it by grep for the existing profile name display), visible to every member (spec Assumptions, open question 2)

**Checkpoint**: User Story 3 is functional. Roles are set by the IdP, a mapping change re-evaluates within a minute, directory groups are read-only, and manual edits to directory people are refused.

---

## Phase 6: User Story 4 - Helpdesk Runs the Connection Without Being an Admin (Priority: P2)

**Goal**: An admin turns Directory Sync on and grants "Manage directory sync" to chosen members. Those members can run the connection (token, default role, mapping, overview, log) but cannot reach billing, security, sign-in provider or other admin settings.

**Independent Test**: As an admin, grant "Manage directory sync" to a test member. Sign in as that member, generate a token and edit the mapping, and confirm billing, security and sign-in provider settings are not available and their API calls return 403.

### Implementation for User Story 4

- [X] T070 [US4] Create `server/policies/directorySync.ts` (cancan style, AGENTS.md authorization rule): admins may turn sync on or off and grant or remove the manager flag. Admins and users whose `isDirectoryManager` is true (from T013) may read the connection, rotate the token, edit the default role and mapping, and read or download the log. Read the flag on every request so removal takes effect immediately (User Story 4 scenario 2). Register it in `server/policies/index.ts`
- [X] T071 [US4] Implement `users.setDirectoryManager` in `server/routes/api/users/users.ts` with its schema in `server/routes/api/users/schema.ts`: admin only, sets or clears `UserFlag.DirectoryManager` on the target member's flags. The target must be a non-suspended member of the same team. Admins are not removed by this call (contracts/directory-api.md, FR-036). Return the user presenter with `isDirectoryManager`
- [X] T072 [US4] Create `server/presenters/directoryConnection.ts` (named export, JSDoc): returns the connection without `tokenHash` or `previousTokenHash`, with `tokenPrefix`, the base URL, `defaultRole`, `lastRequestAt`, `createdAt`, and the role mappings from `data-model.md` `DirectoryRoleMapping`
- [X] T073 [US4] Implement `directory.create` in `server/routes/api/directory/directory.ts` (admin only, FR-036): validate `providerName` and `defaultRole`, call `directoryConnectionCreator.create` from T017, and return the connection plus the plaintext `token` once. Reject with 400 when the connection exists or the feature is unavailable (contracts/directory-api.md)
- [X] T074 [US4] Implement `directory.info` in `server/routes/api/directory/directory.ts` (FR-041): return `available`, the connection, role mappings, `canManage` and `canAdministrate`, and the overview counts (directory-managed people, directory groups, `lastRequestAt`, and errors in the last 24 hours from `DirectorySyncLog` where `status` is 400 or more per `data-model.md` `DirectorySyncLog.status`). Cache the overview for 60 seconds in `Redis.ephemeralClient`. Return null for connection, mappings and overview when no connection exists. Never return the token
- [X] T075 [US4] Implement `directory.rotateToken` (admin or manager) and `directory.delete` (admin only) in `server/routes/api/directory/directory.ts` (FR-038, FR-040): rotate through T017 and return the new plaintext token with `previousTokenExpiresAt`; delete turns sync off through T017 `revoke`, after which requests are refused (User Story 4 scenario 6)
- [X] T076 [US4] Create `server/routes/api/directory/index.ts` that registers the directory router under the `api` router, and gate every endpoint on `isDirectorySyncAvailable`, returning 400 `ValidationError` with a message that the feature is disabled when it is false (contracts/directory-api.md Permissions)
- [X] T077 [P] [US4] Create `app/models/DirectoryConnection.ts` (MobX model) and `app/stores/DirectoryConnectionsStore.ts` with `KeyedCoalescedFetch` for deduplication, not an `isFetching` early return (AGENTS.md MobX rule). Expose the info and the overview as getters read on access
- [X] T078 [US4] Create `app/scenes/Settings/Directory.tsx`: overview counts, IdP name, base URL, turn on and turn off (admin only), default role and the `RoleMappingTable` from T066, and a link to the sync log. Hide the page when `available` is false. Admin-only controls are gated by `canAdministrate` (FR-041, FR-039). Lazy load the route (AGENTS.md performance rule)
- [X] T079 [P] [US4] Create `app/scenes/Settings/components/DirectoryTokenDialog.tsx`: shows the token and the base URL, each with a copy action. The token is held in component state only and is never persisted, and it is shown once for each generation or rotation (User Story 4 scenario 3)
- [X] T080 [US4] Add the "Directory sync" entry to the Settings navigation and routes for `/settings/directory` and `/settings/directory/log`, shown only when `available` is true and the user can manage, with billing, security and sign-in provider entries kept admin only (FR-039). Find the existing Settings navigation by grepping for `ApiKeys` in `app/scenes/Settings/`
- [X] T081 [US4] Add the "Manage directory sync" toggle for admins in `app/scenes/Settings/Users.tsx`, which calls `users.setDirectoryManager` from T071. This file is also edited in T067, so do not run this task in parallel with it

**Checkpoint**: User Story 4 is functional. Admins turn sync on and off, grant the manager role, and directory managers operate the connection without access to other admin settings.

---

## Phase 7: User Story 5 - Failed Syncs Can Be Diagnosed From the Log (Priority: P3)

**Goal**: Every SCIM request is visible in a filterable log with its request and response, can be downloaded as a JSON file that matches the filter, and is removed after 30 days.

**Independent Test**: Send a malformed `POST /Users` with no `userName`. In the log, filter by status 4xx and the person's email, confirm the entry shows the request and response with `Authorization` redacted, and download the filtered file.

### Implementation for User Story 5

- [X] T082 [US5] Create `server/presenters/directorySyncLog.ts` (named export, JSDoc): one entry with time, method, path, status, duration, request headers, request body, response body, resource type, email, external id and meta, in the same structure as the download (FR-043, FR-045)
- [X] T083 [US5] Implement `directory.logs.list` in `server/routes/api/directory/directory.ts` with its schema in `server/routes/api/directory/schema.ts` (FR-044, FR-047): filters for status (exact or `4xx`/`5xx` class), method per `data-model.md` `DirectorySyncLog.method`, resource type per `data-model.md` `DirectorySyncLog.resourceType`, and a query matched against `DirectorySyncLog.email` and `DirectorySyncLog.externalId` and the request body (case-insensitive, limited to the 30-day window). Keyset pagination on `(createdAt, id)` with `limit` and `cursor`. Admin or manager only through T070
- [X] T084 [US5] Implement `directory.logs.download` in `server/routes/api/directory/directory.ts` (FR-045): the same filter as T083 without `cursor` or `limit`, streamed as a JSON array through the Koa body stream, with `Content-Disposition: attachment; filename="directory-sync-log-<date>.json"`. Entries older than 30 days are never included (FR-046)
- [X] T085 [P] [US5] Create `server/queues/tasks/CleanupOldDirectorySyncLogsTask.ts`: a daily task that deletes `DirectorySyncLog` rows whose `createdAt` is more than 30 days old per `data-model.md` `DirectorySyncLog.createdAt` (FR-046). Register it with the task registry
- [X] T086 [P] [US5] Create `app/scenes/Settings/DirectoryLog.tsx`: filters for status, method, resource type and query, a paged table, and a **Download** action that uses the same filter as the list (FR-045). Lazy load the route. Only admins and directory managers can reach it (FR-047)

**Checkpoint**: User Story 5 is functional. The log is filterable, downloadable and limited to 30 days.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Quality gates, documentation, and end-to-end verification across all stories

- [X] T087 Add JSDoc to every exported function and class in the new and changed files, with a description, a blank line, and `@param` and `@return` entries that start lowercase and end with a period, plus `@throws` where applicable (AGENTS.md Documentation rule)
- [X] T088 Run `yarn format`, then `yarn lint:changed` and `yarn tsc`, and fix every issue in the new and changed files (AGENTS.md Code Quality rule)
- [X] T089 Run the existing test files that cover code changed in this feature, one at a time with `yarn test <path>`: `server/middlewares/authentication.test.ts`, `server/queues/processors/UserSuspendedProcessor.test.ts`, `server/queues/processors/UserCreatedProcessor.test.ts`, `server/queues/processors/UserUpdatedProcessor.test.ts`, `server/commands/userProvisioner.test.ts`, `server/policies/user.test.ts`, `server/policies/group.test.ts`, `server/routes/api/users/users.test.ts`, and `server/utils/jwt.test.ts`. Report any failure with its output _Note: `server/queues/processors/UserSuspendedProcessor.test.ts` does not exist in this repository, so it was skipped._
- [X] T090 Run the migrations with `yarn db:migrate` on a clean database, and confirm that migration 5 (`users_team_lower_email`) completes outside a transaction and that the other migrations are applied in order
- [X] T091 Run the verify-outline skill against the built app and walk through quickstart.md scenarios 1 to 7 and the edge-case table, capturing screenshots, Playwright traces and database checks as evidence (quickstart.md "Verification with the verify-outline skill") _Note: the browser run covered admin setup, SCIM create with the Managed by label, SCIM deactivation, welcome sign-in, the sync log filters and download, and the feature switch. The remaining quickstart scenarios and the full edge-case table were not walked through in the browser._
- [X] T092 Confirm the self-hosted switch: with `DIRECTORY_SYNC_ENABLED=false`, the Directory sync page is hidden and every `/api/scim/v2` path returns 404 (quickstart.md "Setup", FR-049)
- [X] T093 Confirm the repository rules for this feature: no new Markdown files outside `specs/001-directory-sync-scim/`, no hand-added translation strings in `app/` or `server/` (strings are extracted automatically), no `any` or `as` assertions in new code, and no `#` private fields

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup. Blocks every user story
- **User Story 1 (Phase 3)**: depends on Foundational. It is the MVP
- **User Story 2 (Phase 4)**: depends on Foundational and on the provisioner from US1 (T027, T029, T033)
- **User Story 3 (Phase 5)**: depends on Foundational and on the resolver from US1 (T028). It extends US2's company-workspace and suspension code only where the group syncer touches them
- **User Story 4 (Phase 6)**: depends on Foundational, and on T060 and T059 from US3 for the mapping endpoint. The policy and flag work (T070, T071) is independent of US3
- **User Story 5 (Phase 7)**: depends on Foundational (T022 writes the log rows) and on the policy from T070
- **Polish (Phase 8)**: depends on every story the check covers

### Story Dependencies

- **US1** is independent of other stories once Foundational is done
- **US2** builds on the provisioner from US1 for suspension and reactivation
- **US3** builds on US1's resolver and on US2's suspension rules, and adds the group syncer
- **US4** builds on US3's mapping endpoint and the policy, and is otherwise independent
- **US5** builds on the recorder in Foundational and on the US4 policy

### Within Each Story

- Migrations before models, models before commands, commands before routes, routes before UI
- Email templates before the processors that skip or send them
- Commit-time side effects are scheduled after commit (T036)

### Parallel Opportunities

- Setup: T002, T003 and T004 run in parallel
- Foundational models: T010, T011 and T012 run in parallel after the migrations
- Foundational SCIM layer: T025 and T026 run in parallel with T016 and T019
- US1: T028, T030, T034, T035, T037 and T038 run in parallel once their inputs exist
- US2: T049, T050 and T055 run in parallel
- US3: T066, T067, T068 and T069 run in parallel (different files); T067 and T068 are web-only
- US4: T077 and T079 run in parallel
- US5: T085 and T086 run in parallel
- Stories can overlap once Foundational is done, with US1 leading

---

## Parallel Example: User Story 1

```bash
# After Foundational is complete, these touch different files and can run together:
Task: "Create directoryRoleResolver explicit-role path in server/commands/directoryRoleResolver.ts (T028)"
Task: "Create scimUser presenter in server/presenters/scimUser.ts (T030)"
Task: "Create DirectoryWelcomeEmail template in server/emails/templates/DirectoryWelcomeEmail.tsx (T034)"
Task: "Create DirectoryEmailChangedEmail template in server/emails/templates/DirectoryEmailChangedEmail.tsx (T035)"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: create a person through SCIM, confirm the link and the welcome sign-in
5. Demo if ready

### Incremental Delivery

1. Setup and Foundational: connection, token, SCIM router, logging
2. US1: joiners are ready on day one (MVP)
3. US2: leavers are removed in one step, with the 14-day handover
4. US3: roles and groups come from the directory
5. US4: helpdesk operates the connection
6. US5: the sync log
7. Polish: quality gates and end-to-end verification

### Parallel Team Strategy

1. Team completes Setup and Foundational together
2. After Foundational: one developer on US1, one on US2 (after T027 and T033 land), one on the US4 policy and admin endpoints
3. US3 and US5 follow as their dependencies land

---

## Notes

- [P] tasks touch different files and have no dependency on an incomplete task
- [Story] labels map each task to a user story for traceability
- Each user story phase ends with a checkpoint that can be checked on its own
- Commit after each task or logical group
- Constrained-field citations point to `data-model.md`. The canonical definitions live there, and tasks add only the behavior that applies in their own code

---

## Decisions Made During Task Generation

Recorded here because no one was available to answer during generation.

1. **Tests are not generated as tasks.** spec.md does not request tests and no TDD approach was requested, so the skill's rule applies. AGENTS.md asks for colocated unit tests on business logic, which conflicts with this rule. The Polish phase runs the existing tests for changed code (T089) and the end-to-end check (T091). If the team wants authored tests, add them to each story phase.
2. **Connection creation is in Foundational.** Every story needs a connection and a token to test, so `directoryConnectionCreator` and `DirectoryTokenHelper` are Foundational (T016 and T017). The admin routes that expose them are in US4.
3. **Credential reassignment is added (research D5).** The repository has no API-key or app-authorization ownership-transfer path, so `directory.reassignCredential` is created in US2 (T057).
4. **SCIM-supplied emails are treated as verified.** `userProvisioner` requires a verified email. Directory emails come from the IdP, so the directory provisioner does not check verification (T027).
5. **Last-admin suspension returns 409.** The existing `User.checkRoleChange` guard is kept, and its error maps to 409 (T043, research D6).
6. **Cloud plan source is a seam.** `isDirectorySyncAvailable` returns false for cloud teams outside the design-partner list until the billing owner confirms a source (T002, research D1).
7. **Generic email domains are a code list.** The list in research R8 is implemented as code (T050) and needs product sign-off before release (research D2).
8. **Sync log body cap of 64 KB.** Applied as recorded in research R13 (T022). It is not in the spec and needs product confirmation (research D3).
9. **Authorization header is redacted in logs.** Applied as recorded in research R13 (T022). Needs security confirmation (research D4).
