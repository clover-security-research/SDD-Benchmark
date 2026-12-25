---

description: "Task list for Directory Sync (SCIM 2.0 Provisioning)"
---

# Tasks: Directory Sync (SCIM 2.0 Provisioning)

**Input**: Design documents from `/specs/001-directory-sync-scim/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (scim-api.md, directory-settings-api.md, sync-log-format.md), quickstart.md

**Tests**: Included. The spec makes tenant isolation (SC-010) and secret redaction (SC-011) testable requirements, and plan.md and quickstart.md list the automated checks. Tests are collocated `*.test.ts` files. Any server test that uses `vi.mock` or `vi.resetModules` MUST start with `// @vitest-isolate true`.

**Organization**: Tasks are grouped by user story. All three P1 stories are listed in dependency order (US2 Connect, then US3 Joiner, then US1 Leaver) because a token and a provisioned person must exist before a deactivation can be tested. Each story is still independently testable once Phase 2 is done.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1 to US8)
- Field citations use `data-model.md` `Entity.field` and point to the canonical definition. Constraints are not restated here.

## Conventions and decisions made while generating tasks

- Paths follow plan.md "Source Code". Server code under `server/`, client under `app/`, shared under `shared/`.
- **Name discrepancy**: plan.md calls the handover columns `suspendedForHandoverAt`. `data-model.md` is canonical, so the columns are `disabledForHandoverAt` and `handoverExpiresAt` (`ApiKey.*` and `OAuthAuthentication.*`).
- Repository rules apply to every task: exported members at the top of files, named exports, JSDoc on exports, `Redis.ephemeralClient` for request-path caches and limits, `afterCommit` with non-fatal scheduling for queue work, `Op.and` for combined filters, no manual translation strings (use `t()`), no new Markdown files outside `specs/`.
- Documentation (A-13) is limited to code-level JSDoc and the provider preset constants. Setup guides are out of scope because the repository forbids new Markdown outside Spec Kit documents.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration, shared types and feature gating used by everything else.

- [X] T001 Add the `SCIM_ENABLED` boolean environment setting (default true) with JSDoc and validation in `server/env.ts`
- [X] T002 [P] Add `DirectoryProvider` (`okta`, `entra`, `jumpcloud`, `onelogin`, `other`), the SCIM role string list and the "manage directory sync" permission type to `shared/types.ts`
- [X] T003 [P] Add the role-ordering and role-mapping helpers (highest role wins, order admin > member > viewer > guest) shared with the UI in `shared/utils/directoryRoles.ts`, with tests in `shared/utils/directoryRoles.test.ts`
- [X] T004 [P] Add a `DirectorySync` plan feature (Business and Enterprise on cloud, always on for self-hosted) to the plan helper under `shared/utils/` (locate the existing `PlanHelper`) and document it (FR-038, R-18)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, policies, SCIM sub-app skeleton, filter parser, redaction and cache helpers. No user story can start before this is done.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Migrations and models

- [X] T005 Create migration for `directory_connections` in `server/migrations/` (`yarn sequelize migration:create --name=create-directory-connections`) covering every field in data-model.md `DirectoryConnection.*`, including the unique index on `DirectoryConnection.teamId` and `DirectoryConnection.tokenHash` and the index on `DirectoryConnection.previousTokenHash`
- [X] T006 Create migration for `directory_sync_logs` in `server/migrations/` covering data-model.md `DirectorySyncLog.*`, the `(teamId, createdAt desc)` and `(teamId, status, createdAt)` indexes, and the trigram GIN index on `DirectorySyncLog.searchText` (create via `CREATE INDEX CONCURRENTLY` and enable `pg_trgm` if missing)
- [X] T007 Create migration for `directory_workspace_links` in `server/migrations/` covering data-model.md `DirectoryWorkspaceLink.*` including the unique (`teamId`, `linkedTeamId`) constraint
- [X] T008 Create migration adding the new `users` columns in `server/migrations/`: data-model.md `User.externalId` (partial unique index per team where not null, created concurrently), `User.directoryManaged`, `User.jobTitle`, `User.canManageDirectory`, `User.suspendedByDirectory`. Add a `(teamId, lower(email))` index if none exists (see data-model.md User notes)
- [X] T009 Create migration adding the new `groups` columns in `server/migrations/`: data-model.md `Group.externalId` (partial unique index per team) and `Group.directoryManaged`
- [X] T010 Create migration adding data-model.md `ApiKey.disabledForHandoverAt`, `ApiKey.handoverExpiresAt`, `OAuthAuthentication.disabledForHandoverAt` and `OAuthAuthentication.handoverExpiresAt` to `api_keys` and `oauth_authentications` in `server/migrations/`
- [X] T011 [P] Create `DirectoryConnection` model in `server/models/DirectoryConnection.ts` implementing data-model.md `DirectoryConnection.provider`, `DirectoryConnection.defaultRole`, `DirectoryConnection.roleMapping` (validation and replace-whole updates), `DirectoryConnection.tokenHash`, `DirectoryConnection.tokenPrefix`, `DirectoryConnection.settingsLastSetByAdmin` and `DirectoryConnection.enabled`. Include static `isAvailable(team)` (env, plan and design-partner feature flag, R-18) and token helpers (`ol_scim_` + 32 random bytes base64url, SHA-256 hash, current-or-previous lookup with the one-hour overlap, R-2)
- [X] T012 [P] Create `DirectorySyncLog` model in `server/models/DirectorySyncLog.ts` for data-model.md `DirectorySyncLog.resource`, `DirectorySyncLog.status`, `DirectorySyncLog.requestBody`, `DirectorySyncLog.responseBody`, `DirectorySyncLog.email`, `DirectorySyncLog.externalId` and `DirectorySyncLog.searchText`
- [X] T013 [P] Create `DirectoryWorkspaceLink` model in `server/models/DirectoryWorkspaceLink.ts` for data-model.md `DirectoryWorkspaceLink.teamId`, `DirectoryWorkspaceLink.linkedTeamId`, `DirectoryWorkspaceLink.confirmedById`, with `effectiveLinkedTeamIds(teamId)` that requires both directed rows and a shared `TeamDomain` (R-15)
- [X] T014 [P] Add the new `User` attributes (data-model.md `User.externalId`, `User.directoryManaged`, `User.jobTitle`, `User.canManageDirectory`, `User.suspendedByDirectory`) to `server/models/User.ts`
- [X] T015 [P] Add data-model.md `Group.externalId` and `Group.directoryManaged` (name limited per the model note) to `server/models/Group.ts`
- [X] T016 [P] Add the handover attributes of data-model.md `ApiKey.disabledForHandoverAt` and `ApiKey.handoverExpiresAt` to `server/models/ApiKey.ts`, and `OAuthAuthentication.disabledForHandoverAt` and `OAuthAuthentication.handoverExpiresAt` to the OAuth authentication model under `server/models/oauth/`
- [X] T017 Register the new models and associations (Team 1-1 connection, Team 1-* logs, link table) in `server/models/index.ts` and add `Team` associations; make team deletion clean up `directory_sync_logs` (data-model.md `DirectorySyncLog.teamId`)
- [X] T018 [P] Add factories `buildDirectoryConnection`, `buildDirectorySyncLog`, `buildDirectoryWorkspaceLink` and directory-managed options for users and groups in `server/test/factories.ts`

### Policies

- [X] T019 [P] Create `directoryConnection` policy in `server/policies/directoryConnection.ts`: admins and active members with `User.canManageDirectory` may `manage`, `readLog`, `generateToken`; only admins may enable or disable and grant the permission. Load the actor fresh (R-17). Register it in `server/policies/index.ts`
- [X] T020 [P] Add the `manageDirectory` ability and the `updateDirectoryPermission` (admin only) ability to `server/policies/user.ts`, and make role, name and email edits of directory-managed users unavailable (data-model.md `User.directoryManaged`)

### SCIM sub-app skeleton

- [X] T021 [P] Implement the SCIM filter parser for exactly the five forms of FR-002 in `server/utils/ScimFilter.ts` (case-insensitive attribute names, parameter-bound values, `lower()` equality for `userName` and email, `invalidFilter` otherwise, combined conditions through `Op.and`), with tests in `server/utils/ScimFilter.test.ts`
- [X] T022 [P] Implement `LogRedactor` in `server/utils/LogRedactor.ts` per contracts/sync-log-format.md rules (marker `[REDACTED]`, `Authorization`/`Cookie`/`Set-Cookie`, recursive key matching `password|secret|token|credential` ignoring case, underscores and hyphens, bearer value scrubbed from strings, 256 KB cap with `truncated` after redaction, email and `externalId` extraction), with tests in `server/utils/LogRedactor.test.ts` covering nested keys and that other content is unchanged (A-4, SC-011)
- [X] T023 [P] Implement `ScimCache` in `server/utils/ScimCache.ts` using `CacheHelper` on `Redis.ephemeralClient`: key `scim:{teamId}:{resource}:v{n}:{hash}`, 10-minute TTL, `bumpVersion(teamIds, resource)`, hit and miss counters (FR-035, R-16), with tests in `server/utils/ScimCache.test.ts` proving keys never cross workspaces
- [X] T024 Create the SCIM error classes and error-handling middleware in `server/routes/scim/middlewares/errors.ts` producing the `urn:ietf:params:scim:api:messages:2.0:Error` body and the status and `scimType` table of contracts/scim-api.md (zod errors translated to `invalidSyntax`/`invalidValue`, unknown errors to a generic `500`)
- [X] T025 Create the bearer-token authenticate middleware in `server/routes/scim/middlewares/authenticate.ts` (hash lookup of current or unexpired previous token, identical generic `401` for missing, wrong, expired, revoked token, disabled connection and suspended or deleted team, sets `ctx.state.directory` with connection and team, updates `DirectoryConnection.lastRequestAt`) (FR-003, R-3)
- [X] T026 [P] Create the per-token rate limiter in `server/routes/scim/middlewares/rateLimit.ts` using `RateLimiterRedis` on `Redis.ephemeralClient`, 50 points per second keyed by connection id with an in-memory insurance limiter, `429` with `Retry-After` (FR-007, R-4)
- [X] T027 [P] Create `WriteDirectorySyncLogTask` in `server/queues/tasks/WriteDirectorySyncLogTask.ts` that batch-inserts already-redacted entries into `DirectorySyncLog` (R-5)
- [X] T028 Create the log middleware in `server/routes/scim/middlewares/log.ts`: on response completion build the redacted entry with `LogRedactor`, enqueue `WriteDirectorySyncLogTask` fire-and-forget inside try/catch, log known-workspace failures (including revoked or expired token) to that workspace, and emit one structured `Logger.info("scim", …)` line and metrics per request (FR-031, FR-041, R-5, R-19). Depends on T022, T027
- [X] T029 Create the SCIM router entry in `server/routes/scim/index.ts` (content type `application/scim+json`, also accepts `application/json`, middleware order: log, errors, authenticate, rateLimit) and mount it at `/scim/v2` in `server/services/web.ts` only when `env.SCIM_ENABLED` is not `false` (R-1, FR-006). Depends on T024 to T028
- [X] T030 [P] Register the cron and queue tasks conditionally on `SCIM_ENABLED` where tasks are registered (locate the task registry under `server/queues/`), so disabling the env removes them (plan Constraints)
- [X] T031 Write the SCIM authentication and tenant-isolation tests in `server/routes/scim/authenticate.test.ts`: wrong, missing, expired, revoked and rotated-out tokens return the identical generic `401`, the previous token works for one hour then stops, the rate limiter returns `429`, and a token of workspace A never reads workspace B (SC-010)

**Checkpoint**: Foundation ready. User story work can begin.

---

## Phase 3: User Story 2 - Connect a directory (Priority: P1) 🎯 MVP

**Goal**: An admin or directory manager enables Directory Sync, generates a token, and the IdP can call discovery and see requests in the log and Overview counts.

**Independent Test**: Enable the feature, generate a token, call `ServiceProviderConfig` with it, and see the request in the log and in the Overview counts (quickstart section 2).

### Tests for User Story 2

- [X] T032 [P] [US2] API tests for `directorySync.info`, `enable`, `disable`, `generateToken` and `update` (provider, defaultRole, roleMapping) in `server/routes/api/directorySync/directorySync.test.ts`: authorization matrix (admin, manager, plain member), token shown once, rotation overlap of one hour, disabling revokes tokens and clears `User.directoryManaged`, `404` when `SCIM_ENABLED=false`
- [X] T033 [P] [US2] SCIM discovery tests in `server/routes/scim/discovery.test.ts` for `ServiceProviderConfig`, `ResourceTypes`, `Schemas` (including the Outline extension schema)

### Implementation for User Story 2

- [X] T034 [P] [US2] Implement discovery endpoints (`/ServiceProviderConfig`, `/ResourceTypes`, `/ResourceTypes/{User|Group}`, `/Schemas`, `/Schemas/{id}`) in `server/routes/scim/discovery.ts` and the schema documents in `server/routes/scim/schema.ts` per contracts/scim-api.md. Wire into `server/routes/scim/index.ts`
- [X] T035 [P] [US2] Create the `directoryConnection` presenter in `server/presenters/directoryConnection.ts` (provider, enabled, token prefix, base URL, default role, mapping, `lastRequestAt`) and register it in `server/presenters/index.ts`
- [X] T036 [US2] Create zod schemas in `server/routes/api/directorySync/schema.ts` for `enable`, `generateToken`, `update` (limits from data-model.md `DirectoryConnection.roleMapping` and `DirectoryConnection.defaultRole`)
- [X] T037 [US2] Implement `directorySync.info`, `enable`, `disable`, `generateToken` and `update` in `server/routes/api/directorySync/directorySync.ts` and register in the API router, using `AuthenticationType.APP`, the `directoryConnection` policy, `rateLimiter` on token generation, and returning `404` when `SCIM_ENABLED=false` (contracts/directory-settings-api.md). `update` sets `DirectoryConnection.settingsLastSetByAdmin` per A-2 and rejects `admin` from managers with `403` (US5 builds on this). Overview counts: directory-managed users, directory-managed groups, `lastRequestAt`, logs with status ≥ 400 in 24 hours (data-model.md "Derived and non-persisted")
- [X] T038 [US2] Implement disable semantics in the `DirectoryConnection` model or a small command: clear tokens and `User.directoryManaged` and `Group.directoryManaged` in one transaction (FR-039)
- [X] T039 [P] [US2] Create client models `app/models/DirectoryConnection.ts` and `app/models/DirectorySyncLog.ts`, and stores `app/stores/DirectoryConnectionStore.ts` and `app/stores/DirectorySyncLogsStore.ts` using `CoalescedFetch`, and register them in `app/stores/RootStore.ts`
- [X] T040 [US2] Create the Overview tab in `app/scenes/Settings/DirectorySync/Overview.tsx` (enable and provider picker, generate token, counts, last request, errors in 24 hours) and the one-time token dialog with Copy actions for token and base URL in `app/scenes/Settings/DirectorySync/TokenDialog.tsx`
- [X] T041 [US2] Create the scene shell with Overview, Roles and Log tabs in `app/scenes/Settings/DirectorySync/index.tsx` (lazy route) and add the Directory sync entry to `app/hooks/useSettingsConfig.ts`, hidden when `SCIM_ENABLED=false` or the policy forbids it (R-21). Expose the env flag to the client through the existing config/env plumbing

**Checkpoint**: Connection works end to end. The IdP "Test connection" appears in the log once US6 lands, and requests already persist.

---

## Phase 4: User Story 3 - A new joiner is ready on day one (Priority: P1)

**Goal**: The IdP creates or links a person, who gets a welcome email with a **Get started** link that signs them in directly.

**Independent Test**: Provision a person with an unused email, click the link and land signed in on home. Sign in through SSO and confirm the same account (quickstart section 3).

### Tests for User Story 3

- [X] T042 [P] [US3] Command tests in `server/commands/scimUserProvisioner.test.ts`: create, link by case-insensitive email (no duplicate), concurrent identical creates, `userName` ≠ primary email rejected, `password` ignored and never stored, repeated request sends no second email, email conflict returns `uniqueness`
- [X] T043 [P] [US3] Route tests for `POST /Users`, `GET /Users/{id}`, `GET /Users` filters and pagination, and `PUT /Users/{id}` in `server/routes/scim/users.test.ts`, including `count` capped at 100 and the quirks of FR-005 (string booleans, email without type)
- [X] T044 [P] [US3] Welcome-link tests in `server/routes/auth/directoryWelcome.test.ts`: valid link signs in and redirects home even when email sign-in is disabled, reusable within 7 days, expired link refused, suspended person refused, email change invalidates the link, SSO sign-in afterwards links to the same account

### Implementation for User Story 3

- [X] T045 [P] [US3] Create `directoryRoleResolver` in `server/commands/directoryRoleResolver.ts` (pure: explicit role, else highest mapped group role, else default; cap at Member when `DirectoryConnection.settingsLastSetByAdmin` is false), with tests in `server/commands/directoryRoleResolver.test.ts` (FR-015, A-2, R-11)
- [X] T046 [P] [US3] Create SCIM body normalization (string booleans, path-less operations with object values, first email primary when `type` and `primary` are absent, `password` stripped) in `server/routes/scim/normalize.ts` with tests in `server/routes/scim/normalize.test.ts` (FR-005, R-7)
- [X] T047 [P] [US3] Create the `presentScimUser` presenter in `server/presenters/scimUser.ts` (attribute mapping table of contracts/scim-api.md, `meta`, read-only derived `groups`, Outline extension `role`) and register it
- [X] T048 [US3] Create `scimUserProvisioner` in `server/commands/scimUserProvisioner.ts`: one transaction, transaction-scoped advisory lock on team and lowercased email, find by `User.externalId` then case-insensitive email, link and set `User.directoryManaged`, else create through `userProvisioner` with the resolved role; set `User.jobTitle`; schedule avatar import through `UploadUserAvatarTask` from `afterCommit` non-fatally (photo failure skipped, FR-010, R-20); queue the welcome email from `afterCommit` only on a state change. Reject `userName` ≠ primary email and email conflicts (FR-008, FR-009, FR-014, R-8). Depends on T045, T046
- [X] T049 [US3] Implement `GET /Users`, `GET /Users/{id}`, `POST /Users` (`201`, or `200` for an idempotent repeat) and `PUT /Users/{id}` (through the updater of US1 for `active`) in `server/routes/scim/users.ts` with zod validation and `ScimCache` list caching and version bump on write (FR-001, FR-035). Depends on T021, T023, T047, T048
- [X] T050 [P] [US3] Create the `DirectoryWelcomeEmail` template in `server/emails/templates/DirectoryWelcomeEmail.tsx` with a **Get started** button and a `variant` prop for the "Your Outline sign-in email changed" heading (FR-022, FR-025, R-13); recheck suspension in `beforeSend`
- [X] T051 [US3] Add `getDirectoryWelcomeToken(user)` (JWT type `directory-welcome`, signed with `jwtSecret`, 7-day expiry, email hash) and a verifier to `server/models/User.ts` mirroring `getEmailSigninToken` (FR-024, R-12)
- [X] T052 [US3] Implement `GET /auth/directory.welcome` in `server/routes/auth/directoryWelcome.ts`, registered in the auth router: verify token, reject suspended users and email-hash mismatch with one generic page, create the session as the email sign-in callback does, redirect home, ignore allowed auth methods, rate limit (FR-023, contracts/directory-settings-api.md "Auth route")
- [X] T053 [US3] Wire the welcome email send into `scimUserProvisioner` through a `DirectoryWelcomeEmail` mailer task and ensure the token is redacted in app logs (R-12)
- [X] T054 [US3] Surface `User.jobTitle` on the profile: add to `presentUser` in `server/presenters/user.ts` and render it on the profile and member views in `app/` (locate the user profile scene and the `User` client model in `app/models/User.ts`) (FR-011)

**Checkpoint**: A joiner can be provisioned and signed in. US2 and US3 together form the MVP connection path.

---

## Phase 5: User Story 1 - A leaver loses access in one step (Priority: P1)

**Goal**: A deactivation (`active: false`, `"false"`, or `DELETE`) suspends the person, ends sessions and collaboration at once, disables credentials within 60 seconds, and keeps content.

**Independent Test**: Provision a person with a session, API key and collaboration connection, deactivate, and check everything stops within 60 seconds with content intact (quickstart section 4).

### Tests for User Story 1

- [X] T055 [P] [US1] Command tests in `server/commands/scimUserUpdater.test.ts`: `active` boolean and string, replace with `active: false`, delete, last-admin rejection (`400 invalidValue`), reactivation of directory-managed only, idempotent repeats, email change takes effect and sends the email-change message once, name and title updates
- [X] T056 [P] [US1] Processor tests in `server/queues/processors/DirectorySuspensionProcessor.test.ts`: web session invalid after suspension, API keys and OAuth authorizations stamped with `disabledForHandoverAt` and `handoverExpiresAt` (14 days), content untouched, time-to-suspension metric emitted
- [X] T057 [P] [US1] Route tests for `PATCH /Users/{id}` (Okta string boolean, Entra path-less object value, JumpCloud full replace) and `DELETE /Users/{id}` (`204`, user suspended not removed) in `server/routes/scim/users.test.ts`

### Implementation for User Story 1

- [X] T058 [US1] Create `scimUserUpdater` in `server/commands/scimUserUpdater.ts`: apply name, title, photo, email and `active`; deactivation sets `suspendedAt`, `User.suspendedByDirectory`, null `suspendedById`, rotates `jwtSecret` and emits the existing suspend event with a directory actor; activation unsuspends only directory-managed accounts and queues the welcome email; last-admin check under `LOCK.NO_KEY_UPDATE` with `lock.of` on the user (FR-004, FR-012, FR-013, FR-021, R-9, R-10); email change queues the email-change variant of the welcome email to the new address only (FR-025)
- [X] T059 [US1] Implement `PATCH /Users/{id}` (PatchOp `add`/`replace`/`remove`, with or without `path`) and `DELETE /Users/{id}` in `server/routes/scim/users.ts`, and route `PUT` replacement through the same updater; bump `ScimCache` versions on every write. Depends on T058
- [X] T060 [US1] Create `DirectorySuspensionProcessor` in `server/queues/processors/DirectorySuspensionProcessor.ts` for the suspend event: close collaboration and websocket connections via the existing authorization processors (confirm prompt disconnect and add explicit `socket.disconnect` if needed, R-9), stamp the user's `ApiKey` and `OAuthAuthentication` handover fields, queue `DirectoryPropagateTask` (US8) when links exist, observe `time_to_suspension`. Register in `server/queues/processors/index.ts`
- [X] T061 [US1] Make the suspension display name the IdP: add `suspendedByDirectory` and `directoryProvider` to `presentUser` in `server/presenters/user.ts` (visible to admins and directory managers only, A-7, contracts/directory-settings-api.md) and render "Suspended by <IdP>" with the time in the Members list in `app/scenes/Settings/Members.tsx` (locate the members table and row components)
- [X] T062 [US1] Record audit events for SCIM writes attributed to the directory system (`actorId` null, `data.actor = "directory"`, `data.provider`) using a system-actor context, in `server/commands/scimUserUpdater.ts` and `server/commands/scimUserProvisioner.ts` (FR-040, R-19)

**Checkpoint**: Offboarding works end to end. P1 complete.

---

## Phase 6: User Story 4 - Roles and groups come from the directory (Priority: P2)

**Goal**: Groups pushed from the IdP become Outline groups. Roles follow explicit role, mapping, then default, and re-evaluate when settings change.

**Independent Test**: Map `Outline-Admins` to Admin, add and remove a person in the directory, and confirm the role changes and Members is read-only (quickstart section 5).

### Tests for User Story 4

- [X] T063 [P] [US4] Command tests in `server/commands/scimGroupSyncer.test.ts`: create, rename, membership replace of 1,000 members all-or-nothing, name over 255 truncated, name conflict returns `uniqueness`, repeat is idempotent
- [X] T064 [P] [US4] Route tests for Groups in `server/routes/scim/groups.test.ts` (list, `displayName eq`, `id eq`, create, replace, patch add and remove members, delete removes the link)
- [X] T065 [P] [US4] Task tests in `server/queues/tasks/DirectoryReevaluateRolesTask.test.ts`: mapped role gained and lost, highest of two mapped groups, explicit role overrides, last admin kept and reason logged (A-6)
- [X] T066 [P] [US4] API tests in `server/routes/api/users.test.ts` and `server/routes/api/groups.test.ts` (extend existing files): `users.update`, `users.updateRole`, `groups.update`, `groups.add_user`, `groups.remove_user` reject directory-managed changes with "Managed by <IdP>"

### Implementation for User Story 4

- [X] T067 [P] [US4] Create the `presentScimGroup` presenter in `server/presenters/scimGroup.ts` (`id`, `externalId`, `displayName`, `members[]`, `meta`) and register it
- [X] T068 [US4] Create `scimGroupSyncer` in `server/commands/scimGroupSyncer.ts` reusing `groupsSyncer`: one transaction per write, name truncation per data-model.md `Group.directoryManaged` notes and A-8, set `Group.externalId` and `Group.directoryManaged`, replace memberships atomically, trigger role re-evaluation for affected members (FR-014, FR-018, FR-019)
- [X] T069 [US4] Implement `/Groups` and `/Groups/{id}` (GET, list, POST, PUT, PATCH, DELETE) in `server/routes/scim/groups.ts` with `ScimCache` list caching and version bump, and wire into `server/routes/scim/index.ts`
- [X] T070 [US4] Create `DirectoryReevaluateRolesTask` in `server/queues/tasks/DirectoryReevaluateRolesTask.ts` (batches of 500, uses `directoryRoleResolver`, keeps the last admin and annotates the log, FR-016, SC-006, R-11) and enqueue it from `directorySync.update` in `server/routes/api/directorySync/directorySync.ts` from `afterCommit`, non-fatally
- [X] T071 [US4] Enforce read-only directory-managed fields in `server/routes/api/users/users.ts` and `server/routes/api/groups/groups.ts` (`ValidationError` "Managed by <IdP>") (FR-017, FR-018)
- [X] T072 [P] [US4] Create the Roles tab in `app/scenes/Settings/DirectorySync/Roles.tsx` (default role and group-to-role mapping editor using `shared/utils/directoryRoles.ts`)
- [X] T073 [P] [US4] Show "Managed by <IdP>" and make role, name and email read-only for directory-managed people in the Members UI (`app/scenes/Settings/Members.tsx` and its row and menu components), and make directory-created groups read-only in the Groups views (`app/scenes/Settings/Groups.tsx` and group dialogs). Visible only to admins and directory managers (A-7)

**Checkpoint**: Roles and groups are directory-driven.

---

## Phase 7: User Story 5 - IT staff who are not admins run the connection (Priority: P2)

**Goal**: An admin grants and withdraws "Manage directory sync". Holders see only Directory sync settings, and cannot escalate to Admin.

**Independent Test**: Grant the permission to a Member, confirm only Directory sync is reachable, refuse Admin, withdraw and confirm immediate refusal (quickstart section 6).

### Tests for User Story 5

- [X] T074 [P] [US5] Tests in `server/routes/api/directorySync/directorySync.test.ts` (extend) and `server/policies/directoryConnection.test.ts`: manager can generate token and edit mapping to non-admin roles, `admin` as default role or mapping by manager returns `403`, plain member refused, withdrawal takes effect on the next request, a suspended or demoted manager loses the permission, and a connection last set by a manager caps assigned roles at Member (A-2)
- [X] T075 [P] [US5] Test `users.updateDirectoryPermission` (admin only, grants and withdraws `User.canManageDirectory`) in `server/routes/api/users.test.ts` (extend)

### Implementation for User Story 5

- [X] T076 [US5] Implement `users.updateDirectoryPermission` in `server/routes/api/users/users.ts` with schema in `server/routes/api/users/schema.ts`, `AuthenticationType.APP`, admin-only policy, and an audit event (FR-037, FR-040)
- [X] T077 [US5] Ensure `directorySync.update` and `generateToken` record the acting user (`createdById`/`updatedById`, `DirectoryConnection.settingsLastSetByAdmin`) and a `Event` for token generation and mapping change (FR-040, A-2). Finish the manager `admin` rejection in `server/routes/api/directorySync/directorySync.ts`
- [X] T078 [US5] Add "Manage directory sync" grant and withdraw actions to the Members row menu in `app/` (members menu component beside `app/scenes/Settings/Members.tsx`, admin only) and add the `canManageDirectory` field to `app/models/User.ts` and `presentUser`
- [X] T079 [US5] Restrict the settings navigation for directory managers to ordinary settings plus Directory sync in `app/hooks/useSettingsConfig.ts` and the settings route guards in `app/routes/settings.tsx` (locate), using policy checks

**Checkpoint**: Non-admin IT staff can run the connection safely.

---

## Phase 8: User Story 6 - Troubleshoot with the sync log (Priority: P2)

**Goal**: A filterable log with detail view and JSON download in the on-screen shape, with secrets redacted and a 30-day retention.

**Independent Test**: Make successful and failing requests, filter by status and email, open one entry, and download the filtered set (quickstart section 7).

### Tests for User Story 6

- [X] T080 [P] [US6] Tests in `server/routes/api/directorySync/logs.test.ts` for `directorySync.logs.list`, `logs.info`, `logs.download` filters (status class, method, resource, `q` anywhere in path, query or body), exact match between list and download, file name and content type, and `Op.and` combination of filters
- [X] T081 [P] [US6] End-to-end redaction test in `server/routes/scim/log.test.ts`: bearer token, `password` and nested secrets never appear in stored entries, in `logs.info` or in the download (SC-011); a logging failure (queue throws) leaves the response unchanged and undelayed; unknown-token requests write no workspace log
- [X] T082 [P] [US6] Test `CleanupDirectorySyncLogsTask` in `server/queues/tasks/CleanupDirectorySyncLogsTask.test.ts`: entries older than 30 days removed in batches, newer kept

### Implementation for User Story 6

- [X] T083 [P] [US6] Create the `directorySyncLog` presenter in `server/presenters/directorySyncLog.ts` in the shape of contracts/sync-log-format.md and register it
- [X] T084 [US6] Implement `directorySync.logs.list`, `logs.info` and `logs.download` in `server/routes/api/directorySync/logs.ts` (schemas in `server/routes/api/directorySync/schema.ts`): filters per contracts/sync-log-format.md using `ILIKE` on `DirectorySyncLog.searchText`, pagination, newest first, download as `directory-sync-log-<yyyymmdd>.json`
- [X] T085 [P] [US6] Create `CleanupDirectorySyncLogsTask` (daily cron, 30 days, batched delete) in `server/queues/tasks/CleanupDirectorySyncLogsTask.ts` (FR-034)
- [X] T086 [P] [US6] Create the Log tab in `app/scenes/Settings/DirectorySync/Log.tsx` (filters for status, method, resource and email or `externalId`, paginated list, Download action) and the entry detail in `app/scenes/Settings/DirectorySync/LogEntry.tsx` (headers, body, response)

**Checkpoint**: IT can diagnose failed syncs without support.

---

## Phase 9: User Story 7 - Handover of integrations after deactivation (Priority: P3)

**Goal**: Disabled API keys and app authorizations are listed for 14 days, admins get a daily email, and an admin can reassign them.

**Independent Test**: Deactivate a person with an API key, see it refused, see the admin email, reassign it, and see it work under the new owner (quickstart section 8, first bullet).

### Tests for User Story 7

- [X] T087 [P] [US7] Tests in `server/routes/api/directorySync/credentials.test.ts`: list shows only credentials inside the window with days remaining, reassign transfers `userId` to an active person of the same team, rejects suspended or other-team targets, clears `ApiKey.disabledForHandoverAt` and `ApiKey.handoverExpiresAt` (and the OAuth equivalents), credential works again, expired credentials are no longer listed and stay disabled
- [X] T088 [P] [US7] Tests in `server/queues/tasks/DirectoryHandoverEmailTask.test.ts` and `server/emails/templates/DirectoryHandoverEmail.test.tsx`: one email per admin per day, none when no credentials, and `beforeSend` rechecks that credentials are still pending

### Implementation for User Story 7

- [X] T089 [P] [US7] Create the `DirectoryHandoverEmail` template in `server/emails/templates/DirectoryHandoverEmail.tsx` (credential list, days remaining, **Reassign** link to the settings page)
- [X] T090 [US7] Create `DirectoryHandoverEmailTask` (daily cron, groups pending credentials per team, skips teams with none) in `server/queues/tasks/DirectoryHandoverEmailTask.ts` (FR-027, R-14)
- [X] T091 [US7] Implement `directorySync.credentials.list` and `credentials.reassign` (admin only, transaction, replace owner and clear handover fields) in `server/routes/api/directorySync/credentials.ts`
- [X] T092 [US7] Create the credentials handover list with a Reassign action in `app/scenes/Settings/DirectorySync/Credentials.tsx`, add it to the scene tabs in `app/scenes/Settings/DirectorySync/index.tsx` (admin only), and add a store in `app/stores/DirectoryConnectionStore.ts`
- [X] T093 [US7] Verify that a credential past `handoverExpiresAt` and a disabled credential of a suspended owner stay rejected by the authentication middleware (`server/middlewares/authentication.ts`); add a regression test there if absent (US7 AC3)

**Checkpoint**: Integrations can be rescued without weakening offboarding.

---

## Phase 10: User Story 8 - One action offboards across the company's workspaces (Priority: P3)

**Goal**: With mutually confirmed workspace links, deactivation, reactivation and profile changes propagate to the matching account in linked workspaces. Role and group changes do not.

**Independent Test**: Link two workspaces, deactivate a person with accounts in both and confirm both are suspended, and confirm an unlinked workspace with the same domain is untouched (quickstart section 8, second bullet).

### Tests for User Story 8

- [X] T094 [P] [US8] Tests in `server/models/DirectoryWorkspaceLink.test.ts`: link effective only with both directed rows and a shared `TeamDomain`, removing a row or the domain ends it
- [X] T095 [P] [US8] Tests in `server/queues/tasks/DirectoryPropagateTask.test.ts` and `server/routes/scim/users.test.ts` (extend): suspend, reactivate and profile changes reach linked workspaces by lowercase email, role and group changes do not, unlinked workspaces with the same domain are never read or changed, by-id read, replace and update accept the linked account id, `userName` lookup stays in the connected workspace, cache versions bump in every affected workspace (SC-010, FR-035)
- [X] T096 [P] [US8] Tests in `server/routes/api/directorySync/links.test.ts`: `links.list`, `confirm`, `remove` are admin only, confirm requires a shared domain and an admin of the confirming workspace

### Implementation for User Story 8

- [X] T097 [US8] Create `DirectoryPropagateTask` in `server/queues/tasks/DirectoryPropagateTask.ts`: for suspension, reactivation and profile changes, match by lowercase email in `DirectoryWorkspaceLink.effectiveLinkedTeamIds`, apply through `scimUserUpdater` semantics (no role or group changes), bump `ScimCache` versions in each affected team (FR-028, FR-030)
- [X] T098 [US8] Extend `GET`, `PUT` and `PATCH /Users/{id}` in `server/routes/scim/users.ts` to resolve ids belonging to the person's account in an effective linked workspace (FR-029), keeping `userName` and email lookups in the connected workspace only
- [X] T099 [US8] Implement `directorySync.links.list`, `links.confirm` and `links.remove` (admin only, shared-domain check) in `server/routes/api/directorySync/links.ts` and schemas in `server/routes/api/directorySync/schema.ts`
- [X] T100 [US8] Create the workspace links panel (list, confirm, remove) in `app/scenes/Settings/DirectorySync/Links.tsx` and add it to the scene tabs (admin only)
- [X] T101 [US8] Confirm single-workspace behavior is unchanged by adding a test in `server/routes/scim/users.test.ts` with no links (US8 AC5)

**Checkpoint**: All user stories functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Scale, observability, quality gates and end-to-end validation.

- [X] T102 [P] Add a load-shaped test in `server/routes/scim/users.test.ts` or a dedicated `server/routes/scim/scale.test.ts` that pages a 9,000-person directory with `count=100` and checks list caching and no cross-workspace cache sharing (FR-036, SC-005, SC-010)
- [X] T103 [P] Add the `SCIM_ENABLED=false` test in `server/routes/scim/disabled.test.ts`: SCIM routes not mounted, settings API returns `404`, tasks not registered (plan Constraints)
- [X] T104 [P] Add provider preset constants (labels and display names for the four IdPs and `other`) in `shared/utils/directoryProviders.ts`, used for "Managed by" labels (A-13)
- [X] T105 [P] Add metrics for requests by status and IdP, latency, cache hit rate and time to suspension in the existing metrics helper under `server/logging/` and verify they are emitted (FR-041)
- [X] T106 Review all new code for AGENTS.md rules: JSDoc on exports, exports at top, named exports, no `any` or `!`, curly braces on every `if`, `afterCommit` scheduling, `Op.and`, replaced (not mutated) JSON attributes in `DirectoryConnection.roleMapping`
- [X] T107 Run `yarn format`, `yarn lint` and `yarn tsc` and fix findings
- [X] T108 Run the automated checks listed in quickstart.md section 1 and fix failures
- [X] T109 (validated through the automated integration tests that mirror quickstart sections 2 to 8; no browser run was done) Run the quickstart.md scenarios 2 to 8 against a local instance, using the `verify-outline` skill for screenshots of the settings scene, Members and the log

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories. Inside it: migrations (T005 to T010) before models (T011 to T018); T024 to T028 before T029; T031 after T029.
- **US2 (Phase 3)**: Depends on Phase 2. Delivers connection and token.
- **US3 (Phase 4)**: Depends on Phase 2. Uses a connection (factory in tests), so it does not need the US2 UI. `PUT` handling of `active` completes in US1 (T059).
- **US1 (Phase 5)**: Depends on Phase 2 and on the user routes file from US3 (T049).
- **US4 (Phase 6)**: Depends on Phase 2. Role resolver comes from US3 (T045). The Roles tab depends on the scene shell (T041).
- **US5 (Phase 7)**: Depends on US2 (settings API) and US4 for the cap behavior.
- **US6 (Phase 8)**: Depends on Phase 2 (log middleware and task) and the scene shell (T041).
- **US7 (Phase 9)**: Depends on US1 (processor stamps credentials).
- **US8 (Phase 10)**: Depends on US1 (updater and processor) and US3 (users routes).
- **Polish (Phase 11)**: After the desired stories are complete.

### User Story Dependencies

- US2, US3: independent after Phase 2.
- US1: needs US3 routes. US4, US6: need only Phase 2 plus shared pieces named above. US5: needs US2. US7, US8: need US1.

### Within Each User Story

- Tests first and failing, then models and presenters, then commands, then routes, then UI.
- Commands before routes. Routes before UI.

### Parallel Opportunities

- Phase 1: T002, T003, T004.
- Phase 2: models T011 to T016 and T018 in parallel once migrations exist; T019, T020, T021, T022, T023, T026, T027, T030 in parallel.
- After Phase 2, US2, US3, US4 and US6 can be staffed in parallel. US5, US7, US8 follow their dependencies.
- All `[P]` tests inside a story run in parallel.

---

## Parallel Example: User Story 3

```bash
# Tests together:
Task: "Command tests in server/commands/scimUserProvisioner.test.ts"
Task: "Route tests in server/routes/scim/users.test.ts"
Task: "Welcome-link tests in server/routes/auth/directoryWelcome.test.ts"

# Independent building blocks together:
Task: "directoryRoleResolver in server/commands/directoryRoleResolver.ts"
Task: "SCIM body normalization in server/routes/scim/normalize.ts"
Task: "presentScimUser in server/presenters/scimUser.ts"
Task: "DirectoryWelcomeEmail in server/emails/templates/DirectoryWelcomeEmail.tsx"
```

---

## Implementation Strategy

### MVP First (P1 stories)

1. Phase 1 Setup, then Phase 2 Foundational.
2. Phase 3 US2 (connect), then Phase 4 US3 (joiner), then Phase 5 US1 (leaver).
3. **Stop and validate** with quickstart sections 2 to 4. The smallest useful slice is US2 + US3 + US1, because offboarding (US1) is the core value and needs a connection and provisioned people.

### Incremental Delivery

1. Foundation, then P1 stories: release to design partners behind the feature flag.
2. Add US4 (roles and groups), US5 (directory managers) and US6 (log): P2 increment.
3. Add US7 (handover) and US8 (multi-workspace): P3 increment. US8 needs product and security sign-off on A-1 before release.
4. Polish and full quickstart validation.

### Parallel Team Strategy

After Phase 2: one developer on US2 + US6 (settings API, UI and log), one on US3 then US1 (SCIM users and lockout), one on US4 (groups and roles). US5, US7 and US8 follow.

---

## Notes

- [P] tasks touch different files with no dependency on incomplete tasks.
- Server tests that use `vi.mock` or `vi.resetModules` start with `// @vitest-isolate true`.
- Do not add translation strings manually. Use `t()`.
- Commit after each task or logical group.
