---

description: "Task list for Directory Sync (SCIM 2.0 Provisioning)"
---

# Tasks: Directory Sync (SCIM 2.0 Provisioning)

**Input**: Design documents from `/specs/001-directory-sync-scim/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (scim-api.md, directory-api.md, events-and-emails.md), quickstart.md

**Tests**: Included. plan.md ("server tests: colocated `*.test.ts`") and quickstart.md section 1 require colocated Vitest tests. Any test using `vi.mock` or `vi.resetModules` must start with `// @vitest-isolate true`.

**Organization**: Tasks are grouped by user story so each can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1–US7)
- Constrained fields are cited as `data-model.md` `Entity.field`; the canonical constraints live there and are not repeated here.

## Conventions (apply to every task)

- Follow AGENTS.md: named exports at the top of the file, JSDoc on all exports, no `any`, curly braces on every `if`, thin routes, commands for logic.
- SCIM paths are under `server/routes/scim/`, commands under `server/commands/directory/`, RPC under `server/routes/api/directory/`.
- Tests are colocated next to the file under test (`foo.ts` → `foo.test.ts`).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration, shared types and entitlement

- [ ] T001 Add `DIRECTORY_SYNC_ENABLED` (boolean, default true) with JSDoc to `server/env.ts`
- [ ] T002 [P] Add `DirectoryIdp` enum (`okta`, `entra`, `jumpcloud`, `onelogin`, `other`, per `data-model.md` `DirectoryConnection.idp`) and `DirectoryRoleMappingEntry` interface (per `data-model.md` `DirectoryConnection.roleMapping`) in `shared/types.ts`
- [ ] T003 [P] Add `PlanFeature.DirectorySync` in `shared/types/plans.ts` and grant it to Business/Enterprise on cloud and all plans when not cloud-hosted in `shared/utils/PlanHelper.ts`, with tests in `shared/utils/PlanHelper.test.ts`
- [ ] T004 [P] Add limits constants (role-mapping max entries per `data-model.md` `DirectoryConnection.roleMapping`, group name length per the `data-model.md` Group section "Name truncated", log body cap per `data-model.md` `DirectorySyncLog.requestBody`) in `shared/validations.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, policies, SCIM skeleton. MUST complete before any user story.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T005 Create migration adding `externalId`, `directoryConnectionId`, `title`, `isDirectoryManager`, `suspendedByDirectory` to `users` in `server/migrations/` (generate with `yarn sequelize migration:create --name=add-directory-fields-to-users`); fields per `data-model.md` `User.externalId`, `User.directoryConnectionId`, `User.title`, `User.isDirectoryManager`, `User.suspendedByDirectory`; create the partial unique index concurrently
- [ ] T006 Create migration adding `externalId`, `directoryConnectionId` to `groups` in `server/migrations/` (name `add-directory-fields-to-groups`); fields per `data-model.md` `Group.externalId`, `Group.directoryConnectionId`
- [ ] T007 Create migration for `directory_connections` in `server/migrations/` (name `create-directory-connections`); columns per `data-model.md` `DirectoryConnection.teamId`, `DirectoryConnection.createdById`, `DirectoryConnection.idp`, `DirectoryConnection.enabled`, `DirectoryConnection.tokenHash`, `DirectoryConnection.tokenLast4`, `DirectoryConnection.tokenCreatedAt`, `DirectoryConnection.previousTokenHash`, `DirectoryConnection.previousTokenExpiresAt`, `DirectoryConnection.defaultRole`, `DirectoryConnection.roleMapping`, `DirectoryConnection.lastRequestAt`
- [ ] T008 Create migration for `directory_sync_logs` in `server/migrations/` (name `create-directory-sync-logs`); columns and indexes per `data-model.md` `DirectorySyncLog.teamId`, `DirectorySyncLog.status`, `DirectorySyncLog.searchTerms`, `DirectorySyncLog.createdAt` (and remaining fields in that table); no `updatedAt`
- [ ] T009 [P] Create `DirectoryConnection` model in `server/models/DirectoryConnection.ts` (fields per T007 citations; token hash lookup helper covering current and unexpired previous token; `generateToken` returning the plaintext once using `ol_dir_` prefix and `hash()` from `server/utils/crypto`), register in `server/models/index.ts`, factory in `server/test/factories.ts`
- [ ] T010 [P] Create `DirectorySyncLog` model in `server/models/DirectorySyncLog.ts` (immutable; fields per T008 citations), register in `server/models/index.ts`, factory in `server/test/factories.ts`
- [ ] T011 Extend `User` in `server/models/User.ts` with the T005 columns (`data-model.md` `User.externalId`, `User.directoryConnectionId`, `User.title`, `User.isDirectoryManager`, `User.suspendedByDirectory`) and a `BelongsTo` to `DirectoryConnection`; extend `Group` in `server/models/Group.ts` with `data-model.md` `Group.externalId`, `Group.directoryConnectionId`
- [ ] T012 [P] Implement `DirectoryCache` (per-team version counter and cached list helper using `Redis.ephemeralClient`, keys per `data-model.md` "Cache keys", Redis failure bypasses cache) in `server/utils/DirectoryCache.ts` with tests in `server/utils/DirectoryCache.test.ts`
- [ ] T013 Add Sequelize hooks on `User`, `Group` and `GroupUser` in `server/models/User.ts`, `server/models/Group.ts`, `server/models/GroupUser.ts` that bump the team cache version in `afterCommit` (non-fatal), with a test in `server/models/DirectoryCacheHooks.test.ts` proving in-app and bulk changes invalidate
- [ ] T014 [P] Add policy `server/policies/directoryConnection.ts` and abilities in `server/policies/team.ts`: `manageDirectory` (admin or active directory manager, same team, per `data-model.md` `User.isDirectoryManager`), admin-only `toggleDirectory`, `grantDirectoryManager`, `mapAdminRole`; register in `server/policies/index.ts`; tests in `server/policies/directoryConnection.test.ts`
- [ ] T015 [P] Implement the SCIM error class and error-handling middleware (SCIM error schema, `application/scim+json`, status/scimType mapping from `contracts/scim-api.md` "Errors", mapping of `ValidationError` from the last-admin guard to 400 `mutability`) in `server/routes/scim/middlewares/scimErrors.ts` with tests
- [ ] T016 [P] Implement bearer-token authentication middleware in `server/routes/scim/middlewares/authenticate.ts` (hash lookup of `data-model.md` `DirectoryConnection.tokenHash` and unexpired `DirectoryConnection.previousTokenHash`/`DirectoryConnection.previousTokenExpiresAt`; reject when `DirectoryConnection.enabled` is false, env disabled, or no `PlanFeature.DirectorySync`; sets `ctx.state.connection` and team; updates `DirectoryConnection.lastRequestAt` at most once per minute; failures are SCIM 401 and server-log only) with tests including previous-token expiry at exactly one hour
- [ ] T017 [P] Implement restricted filter parser (`eq` only on supported attributes from `contracts/scim-api.md` "Supported filters"; anything else → 400 `invalidFilter`) in `server/routes/scim/filter.ts` with tests
- [ ] T018 [P] Implement PATCH normalizer producing one internal change-set (Okta path+value, Entra path-less object value, string booleans, untyped emails first-is-primary, `emails[type eq "work"].value` valuePath, group `members` add/remove/replace) in `server/routes/scim/patch.ts` with tests per quirk
- [ ] T019 [P] Create Zod schemas for User/Group create, replace and PatchOp bodies in `server/routes/scim/schema.ts` (drops `password` before use; boolean-or-string `active`; extension `role` limited to the `UserRole` values admin/member/viewer/guest else `invalidValue`)
- [ ] T020 [P] Create SCIM presenters in `server/routes/scim/presenters/user.ts`, `server/routes/scim/presenters/group.ts`, `server/routes/scim/presenters/listResponse.ts` (shapes per `contracts/scim-api.md` "User resource"; `active` false when suspended)
- [ ] T021 Create the SCIM Koa app in `server/routes/scim/index.ts` (body parser with size limit, scimErrors, authenticate; mounts routers) and mount it with `mount("/scim/v2", …)` in `server/services/web.ts` before CSRF attachment, returning 404 when `DIRECTORY_SYNC_ENABLED` is false; add a route smoke test in `server/routes/scim/index.test.ts` (401 for missing/invalid token in SCIM format)
- [ ] T022 [P] Implement discovery endpoints (`ServiceProviderConfig`, `ResourceTypes`, `Schemas`, generated from a single capability constant) in `server/routes/scim/discovery.ts` with tests asserting the described capabilities match the contract

**Checkpoint**: Foundation ready — user stories can begin

---

## Phase 3: User Story 1 - Leavers lose access in one step (Priority: P1) 🎯 MVP

**Goal**: IdP deactivation or delete suspends a person and revokes every credential within 60 seconds; content is retained.

**Independent Test**: Using a factory-created connection and token, create a user with a session, API key and OAuth authorization; send `PATCH active:"False"`; verify all credentials fail, documents remain, last-admin is protected, and admins get the revoked list.

### Tests for User Story 1

- [ ] T023 [P] [US1] Unit tests for `userSuspender` in `server/commands/directory/userSuspender.test.ts` (sessions/jwtSecret rotated, API keys soft-deleted, OAuth authorizations destroyed in the same transaction, `users.suspend` event emitted, idempotent for already-suspended, last-admin refused with account unchanged, manually suspended users untouched by reactivation)
- [ ] T024 [P] [US1] Route tests for user get/put/patch/delete in `server/routes/scim/users.test.ts` (boolean and "False" string, Entra path-less, JumpCloud PUT deactivation, DELETE → 204 then GET shows `active:false`, other-workspace id → 404)

### Implementation for User Story 1

- [ ] T025 [US1] Implement `userSuspender` command in `server/commands/directory/userSuspender.ts` (one transaction: set `suspendedAt` and `data-model.md` `User.suspendedByDirectory`, rotate `jwtSecret`, soft-delete API keys recording names, destroy `OAuthAuthentication` rows, emit `users.suspend` with `actorId` null and `data.source = "directory-sync"`; schedule admin email in `afterCommit` non-fatally, only on a real transition; reactivation only when `suspendedByDirectory` is true)
- [ ] T026 [P] [US1] Create `DirectoryAccessRevokedEmail` in `server/emails/templates/DirectoryAccessRevokedEmail.tsx` (lists revoked API key and connected-app names; `beforeSend` returns false when recipient is no longer an active admin) with test
- [ ] T027 [US1] Implement `GET /Users`, `GET /Users/{id}`, `PUT /Users/{id}`, `PATCH /Users/{id}`, `DELETE /Users/{id}` in `server/routes/scim/users.ts` using filter, patch, presenters and `userSuspender`; all queries scoped to the token's `teamId`; list responses served through `DirectoryCache`
- [ ] T028 [US1] Wire last-admin protection: ensure `User.checkRoleChange` guard errors surface as SCIM 400 `mutability` with clear detail in `server/routes/scim/users.ts`, and add cases in `server/routes/scim/users.test.ts`

**Checkpoint**: Leaver flow works end to end and is independently testable (MVP)

---

## Phase 4: User Story 2 - Joiners are ready on day one (Priority: P1)

**Goal**: IdP create provisions or links an account, sends a welcome email, and **Get started** signs the person in.

**Independent Test**: POST a new user and an existing-email user; verify account state, one welcome email for new/reactivated only, password never stored, and that the link signs in (multi-use, 7 days, revoked on suspend/email change/SSO sign-in).

### Tests for User Story 2

- [ ] T029 [P] [US2] Unit tests for `welcomeLink` in `server/commands/directory/welcomeLink.test.ts` (claims per `contracts/events-and-emails.md`, expiry at 7 days, invalid after suspension, email change, jwtSecret rotation, or later SSO authentication)
- [ ] T030 [P] [US2] Unit tests for `userProvisioner` in `server/commands/directory/userProvisioner.test.ts` (case-insensitive link, no duplicate, no email for already-active, `userName`≠primary email → invalidValue, allowed-domain bypass, duplicate externalId → 409, password dropped, create-in-final-state, reactivation sends email once)
- [ ] T031 [P] [US2] Route tests for `POST /Users` and the welcome route in `server/routes/scim/users.test.ts` and `server/routes/auth/directoryWelcome.test.ts` (SSO-only workspace, reuse on second device, expired link → redirect to sign-in)

### Implementation for User Story 2

- [ ] T032 [P] [US2] Implement `welcomeLink` sign/verify in `server/commands/directory/welcomeLink.ts` (JWT `type: "directory-welcome"` signed with the user's `jwtSecret`; SSO check uses `UserAuthentication` timestamps and, if sign-in does not touch them, add a write so the check works)
- [ ] T033 [US2] Implement `GET /auth/directory.welcome` in `server/routes/auth/directoryWelcome.ts` (register in `server/routes/auth/index.ts`; verifies via `welcomeLink`, issues a standard session via `signIn`, redirects to `/home`; failure redirects to `/` with an expired-link notice; rate limited; ignores enabled sign-in methods)
- [ ] T034 [P] [US2] Create `DirectoryWelcomeEmail` in `server/emails/templates/DirectoryWelcomeEmail.tsx` (**Get started** button using `welcomeLink`; heading variant for email change; `beforeSend` returns false for missing or suspended user; missing email config logged, never thrown)
- [ ] T035 [US2] Implement pure `resolveDirectoryRole` in `server/commands/directory/roleResolver.ts` (explicit > highest mapped > `data-model.md` `DirectoryConnection.defaultRole`; order admin > member > viewer > guest) with tests in `server/commands/directory/roleResolver.test.ts`
- [ ] T036 [US2] Implement `userProvisioner` in `server/commands/directory/userProvisioner.ts` (transaction; match by `lower(email)` within `teamId`; set `data-model.md` `User.externalId`, `User.directoryConnectionId`, `User.title`; avatar via existing SSO avatar import; emits `users.create`/`users.update` with directory source marker; schedules welcome email in `afterCommit`)
- [ ] T037 [US2] Implement `POST /Users` in `server/routes/scim/users.ts` (201 with final state, 409 `uniqueness`, password discarded) and extend `PUT`/`PATCH` to use `userProvisioner` and `resolveDirectoryRole`; reactivation (`active:true`) sends the welcome email only for directory-suspended users

**Checkpoint**: Joiner flow independently testable

---

## Phase 5: User Story 3 - Connect a directory and delegate its management (Priority: P1)

**Goal**: Admins enable Directory sync and grant the directory-manager permission; admins and managers generate tokens, set role mapping and view overview.

**Independent Test**: As admin enable and grant a Member the permission; as that Member generate a token and run a connection test; confirm other admin endpoints are denied and admin-only actions refused.

### Tests for User Story 3

- [ ] T038 [P] [US3] API tests for `directory.*` and `users.updateDirectoryManager` in `server/routes/api/directory/directory.test.ts` and `server/routes/api/users/users.test.ts` (admin vs manager matrix per `contracts/directory-api.md`, admin-role mapping and default role refused for managers, API-key auth rejected, token only in `generateToken` response, previous token valid exactly one hour, disable rejects token at once, 404 when operator-disabled)

### Implementation for User Story 3

- [ ] T039 [P] [US3] Add Zod schemas for `directory.*` requests in `server/routes/api/directory/schema.ts` (mapping per `data-model.md` `DirectoryConnection.roleMapping`, role per `data-model.md` `DirectoryConnection.defaultRole`)
- [ ] T040 [P] [US3] Create presenters for `DirectoryConnection` (never includes token; `tokenLast4`, stats) in `server/presenters/directoryConnection.ts`, register in `server/presenters/index.ts`; extend the `User` and `Group` presenters with `title`, `isDirectoryManager`, `directoryManaged`, `directoryIdp`, `suspendedByDirectory`
- [ ] T041 [US3] Implement `directory.info`, `directory.enable`, `directory.disable`, `directory.update`, `directory.generateToken` in `server/routes/api/directory/directory.ts` (`AuthenticationType.APP`, policies from T014; token rotation sets `data-model.md` `DirectoryConnection.previousTokenHash` and `DirectoryConnection.previousTokenExpiresAt` to exactly +1 h; `update` replaces `roleMapping` wholesale; emits `directoryConnections.*` events with the acting user, never token data; stats = provisioned people, groups, lastRequestAt, errors in 24 h), register in `server/routes/api/index.ts`
- [ ] T042 [US3] Implement `users.updateDirectoryManager` (admin only, immediate effect) in `server/routes/api/users/users.ts` with schema in `server/routes/api/users/schema.ts`
- [ ] T043 [P] [US3] Add `DirectoryConnection` client model and `DirectoryConnectionsStore` in `app/models/DirectoryConnection.ts`, `app/stores/DirectoryConnectionsStore.ts`, register in `app/stores/RootStore.ts`; add fields to `app/models/User.ts` and `app/models/Group.ts`
- [ ] T044 [US3] Build the settings page shell with Overview and Token tabs in `app/scenes/Settings/DirectorySync/index.tsx` and `app/scenes/Settings/DirectorySync/components/` (enable/disable for admins, IdP picker, generate token shown once with **Copy** for token and SCIM base URL, overview counts); register in `app/hooks/useSettingsConfig.ts` gated by `can.manageDirectory` and operator flag
- [ ] T045 [US3] Add the directory-manager toggle (admins only) to the member menu in `app/scenes/Settings/components/` (user row menu used by `app/scenes/Settings/Users.tsx`) calling `users.updateDirectoryManager`
- [ ] T046 [US3] Add the Roles tab (default role, mapping editor; Admin options disabled for non-admins) in `app/scenes/Settings/DirectorySync/components/RolesTab.tsx`

**Checkpoint**: Connection and delegation work independently

---

## Phase 6: User Story 4 - Roles and groups come from the directory (Priority: P2)

**Goal**: Pushed groups become Outline groups; roles derive from explicit value, mapping or default and are read-only in Outline.

**Independent Test**: Map `Outline-Admins` to Admin, push the group with one member; member becomes Admin, others unchanged; manual role changes refused.

### Tests for User Story 4

- [ ] T047 [P] [US4] Tests for `groupProvisioner` in `server/commands/directory/groupProvisioner.test.ts` (atomic ≤ 1,000 members with rollback on foreign-workspace member, name truncation per `data-model.md` `Group.externalId` section, collision suffix, delete never removes users)
- [ ] T048 [P] [US4] Tests for `DirectoryRoleReevaluationTask` in `server/queues/tasks/DirectoryRoleReevaluationTask.test.ts` (re-evaluates within batches, idempotent, per-user failures collected with `Promise.allSettled`, last-admin protection)
- [ ] T049 [P] [US4] Route tests for `/Groups` in `server/routes/scim/groups.test.ts` and policy tests for read-only users/groups in `server/policies/group.test.ts` and `server/policies/user.test.ts`

### Implementation for User Story 4

- [ ] T050 [US4] Implement `groupProvisioner` in `server/commands/directory/groupProvisioner.ts` (create/replace/patch/delete in one transaction using `data-model.md` `Group.externalId` and `Group.directoryConnectionId`; recompute roles of affected members through `resolveDirectoryRole`; emits group events with directory source marker)
- [ ] T051 [US4] Implement `GET/POST/PUT/PATCH/DELETE /Groups` in `server/routes/scim/groups.ts` using filter, patch, presenters, cache and `groupProvisioner`; mount in `server/routes/scim/index.ts`
- [ ] T052 [US4] Implement `DirectoryRoleReevaluationTask` in `server/queues/tasks/DirectoryRoleReevaluationTask.ts` and schedule it from `directory.update` in `afterCommit` non-fatally (`server/routes/api/directory/directory.ts`)
- [ ] T053 [US4] Enforce read-only in policies: deny `update`/`delete`/`addUser`/`removeUser` for groups with `directoryConnectionId` in `server/policies/group.ts`, and name/email/role edits for directory-managed users in `server/policies/user.ts`; make `groupsSyncer` in `server/commands/groupSyncer.ts` skip directory groups (verify path first)
- [ ] T054 [US4] Show read-only name, email and role plus "Managed by <IdP>" badge in the Members settings (`app/scenes/Settings/Users.tsx` and its row components in `app/scenes/Settings/components/`), and disable group edit actions in `app/scenes/Settings/Groups.tsx` and `app/scenes/Settings/GroupMembers.tsx` for directory groups

**Checkpoint**: Roles and groups independently testable

---

## Phase 7: User Story 5 - Troubleshoot with the sync log (Priority: P2)

**Goal**: Every authenticated SCIM request is logged redacted; managers can filter, open and download entries.

**Independent Test**: Make a successful and a failing request; filter by 4xx and email; open an entry; download; confirm no token/cookie/password anywhere and truncation marking.

### Tests for User Story 5

- [ ] T055 [P] [US5] Tests for the redaction helper in `server/routes/scim/middlewares/redactSyncLog.test.ts` (authorization/cookie/set-cookie, `password` at any depth case-insensitive, known token strings, truncation flags per `data-model.md` `DirectorySyncLog.requestBodyTruncated` and `DirectorySyncLog.responseBodyTruncated`, `DirectorySyncLog.searchTerms` extracted before truncation)
- [ ] T056 [P] [US5] Tests for sync-log middleware and cleanup in `server/routes/scim/middlewares/syncLog.test.ts` and `server/queues/tasks/CleanupDirectorySyncLogsTask.test.ts` (logging failure never changes response, write not awaited, 30-day removal)
- [ ] T057 [P] [US5] API tests for `directory.logs`, `directory.logs.info`, `directory.logs.download` in `server/routes/api/directory/logs.test.ts` (filters, 30-day window, download equals filtered on-screen shape, max 10,000)

### Implementation for User Story 5

- [ ] T058 [US5] Implement `redactSyncLog` helper and `syncLog` middleware in `server/routes/scim/middlewares/redactSyncLog.ts` and `server/routes/scim/middlewares/syncLog.ts` (detached write with `.catch(Logger.error)`; `data-model.md` `DirectorySyncLog.method`, `DirectorySyncLog.path`, `DirectorySyncLog.resource`, `DirectorySyncLog.query`, `DirectorySyncLog.status`, `DirectorySyncLog.durationMs`, `DirectorySyncLog.requestHeaders`, `DirectorySyncLog.requestBody`, `DirectorySyncLog.responseBody` populated; one `Logger.info("scim", …)` line and `Metrics` per request per `contracts/events-and-emails.md`); add to `server/routes/scim/index.ts` after authenticate
- [ ] T059 [P] [US5] Implement `CleanupDirectorySyncLogsTask` (daily, deletes older than 30 days) in `server/queues/tasks/CleanupDirectorySyncLogsTask.ts` and register in the daily cleanup schedule
- [ ] T060 [US5] Implement `directory.logs`, `directory.logs.info`, `directory.logs.download` in `server/routes/api/directory/logs.ts` with filters on status class, method, resource and `searchTerms` containment (GIN-friendly), 30-day window; register in `server/routes/api/directory/index.ts`
- [ ] T061 [P] [US5] Add `DirectorySyncLog` client model and store in `app/models/DirectorySyncLog.ts` and `app/stores/DirectorySyncLogsStore.ts`, register in `app/stores/RootStore.ts`
- [ ] T062 [US5] Build the Log tab (filters, paginated list, entry detail, **Download** button) in `app/scenes/Settings/DirectorySync/components/LogTab.tsx` and wire into `app/scenes/Settings/DirectorySync/index.tsx`

**Checkpoint**: Sync log independently testable

---

## Phase 8: User Story 6 - IdP compatibility and load (Priority: P2)

**Goal**: The four IdPs work unmodified and a 9,000-person directory polling does not degrade the workspace.

**Independent Test**: Replay recorded IdP request fixtures; send >50 req/s on one token; check caching behavior and workspace isolation.

### Tests for User Story 6

- [ ] T063 [P] [US6] Fixture-based compatibility tests per IdP (Okta, Entra, JumpCloud, OneLogin) in `server/routes/scim/compat.test.ts`
- [ ] T064 [P] [US6] Rate-limit and cache tests in `server/routes/scim/middlewares/rateLimit.test.ts` and `server/routes/scim/cache.test.ts` (429 with `Retry-After: 1` above 50/s, in-app change visible within one request, no cross-workspace results, Redis failure bypasses cache); add a 401 matrix (invalid, revoked, expired previous, missing) in `server/routes/scim/middlewares/authenticate.test.ts`

### Implementation for User Story 6

- [ ] T065 [US6] Add the SCIM rate-limit strategy (50 points per 1 s keyed by `RateLimiter.identifierForCredential(token)`) in `server/utils/RateLimiter.ts` and middleware `server/routes/scim/middlewares/rateLimit.ts` returning SCIM 429; add to `server/routes/scim/index.ts` after authenticate
- [ ] T066 [US6] Audit and fix list/lookup paths in `server/routes/scim/users.ts` and `server/routes/scim/groups.ts`: every list and lookup uses `DirectoryCache` with the query hash, `count` capped at 100, `attributes`/`excludedAttributes` honored, unsupported filters → `invalidFilter`
- [ ] T067 [US6] Fix any quirks surfaced by T063 in `server/routes/scim/patch.ts`, `server/routes/scim/schema.ts` and `server/commands/directory/userProvisioner.ts`

**Checkpoint**: IdP compatibility and load behavior verified

---

## Phase 9: User Story 7 - Profile and email changes (Priority: P3)

**Goal**: Name, title, photo and email changes flow into Outline with notifications.

**Independent Test**: Change each attribute; verify account, uniqueness refusal, mismatch rejection and both emails.

### Tests for User Story 7

- [ ] T068 [P] [US7] Tests for profile and email-change behavior in `server/commands/directory/userProvisioner.test.ts` and `server/routes/scim/users.test.ts` (formatted vs given+family, title, photo import, email change → welcome-variant to new address and info to old address, welcome link invalidated, taken email → 409 `uniqueness` with nothing changed, userName/email mismatch → 400)

### Implementation for User Story 7

- [ ] T069 [P] [US7] Create `DirectoryEmailChangedOldAddressEmail` in `server/emails/templates/DirectoryEmailChangedOldAddressEmail.tsx` (informational, no button; `beforeSend` guard) with test
- [ ] T070 [US7] Extend `userProvisioner` email-change path in `server/commands/directory/userProvisioner.ts` (immediate update; schedule both emails in `afterCommit` non-fatally; `data-model.md` `User.title` and name updates; avatar import)

**Checkpoint**: All user stories complete

---

## Phase 10: Polish & Cross-Cutting Concerns

- [ ] T071 [P] Add event types for `directoryConnections.*` and a `data.source` marker to `server/types.ts`; make audit/event consumers tolerate a null actor (verify existing processors)
- [ ] T072 [P] Cross-workspace isolation test suite covering every SCIM endpoint in `server/routes/scim/isolation.test.ts`
- [ ] T073 [P] Unit tests for `DirectoryConnection` and `DirectorySyncLog` models in `server/models/DirectoryConnection.test.ts` and `server/models/DirectorySyncLog.test.ts`
- [ ] T074 Run `yarn tsc`, `yarn lint`, `yarn format` and fix findings; run the test commands listed in `quickstart.md` section 1
- [ ] T075 Execute the manual walkthrough in `quickstart.md` section 2 (verify-outline skill) and fix discrepancies

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: depends on Setup; blocks all stories
- **US1 (P1)** → **US2 (P1)** → **US3 (P1)**: US2 extends `users.ts` from US1 (T037 after T027); US3 is otherwise independent of US1/US2 (server and UI) and may run in parallel
- **US4 (P2)** depends on US2 (`roleResolver`, `userProvisioner`) and US3 (`directory.update`, T052)
- **US5 (P2)** depends on Foundational and US3 (UI shell T044)
- **US6 (P2)** depends on US1, US2 and US4 route code
- **US7 (P3)** depends on US2
- **Polish** depends on all desired stories

### Within Each Story

Tests first (must fail), then commands/models, then routes, then UI.

### Parallel Opportunities

- Setup T002–T004; Foundational T009/T010, T012, T014–T020, T022 (after migrations land)
- US1 T023/T024/T026; US2 T029–T031, T032, T034; US3 T039/T040/T043; US4 T047–T049; US5 T055–T057, T059, T061
- US1 and US3 can be built concurrently by different developers

## Parallel Example: User Story 1

```text
Task: "Unit tests for userSuspender in server/commands/directory/userSuspender.test.ts"
Task: "Route tests in server/routes/scim/users.test.ts"
Task: "DirectoryAccessRevokedEmail in server/emails/templates/DirectoryAccessRevokedEmail.tsx"
```

## Implementation Strategy

### MVP First (User Story 1)

1. Phase 1 and Phase 2
2. Phase 3 (leaver flow); stop and validate with the independent test
3. Note: provisioning (US2) and the settings UI (US3) are needed before a customer can use it; US1 is validated with factory-created connections

### Incremental Delivery

1. Setup + Foundational
2. US1 → US2 → US3 (all P1; first customer-usable release)
3. US4 → US5 → US6 (P2)
4. US7 (P3), then Polish

## Notes

- Do not create Markdown files outside `specs/`; do not add translation strings manually.
- Commit after each task or logical group.
