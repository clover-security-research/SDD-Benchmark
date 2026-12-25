---

description: "Task list for Directory Sync (SCIM 2.0 provisioning)"
---

# Tasks: Directory Sync (SCIM 2.0 provisioning)

**Input**: Design documents from `/specs/001-directory-sync/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (`scim.openapi.yaml`, `directory-sync-rpc.md`), quickstart.md

**Tests**: Included. plan.md and quickstart.md call for collocated Vitest tests and per-provider SCIM replay fixtures, and AGENTS.md asks for tests on critical paths. Server tests that use `vi.mock` or `vi.resetModules` start with `// @vitest-isolate true`.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1 to US9)
- All paths are relative to the repository root. `P/` below stands for `plugins/directorysync/`.
- Field constraints (length, nullability, enums, uniqueness) are defined in `data-model.md`. Tasks cite `Entity.field` there instead of restating them.
- Follow AGENTS.md: JSDoc on exported members, exports at the top of the file, named exports, no `any`, curly braces on every `if`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Plugin skeleton and shared types

- [X] T001 Create `P/plugin.json` and the directory skeleton (`P/server/{api/scim,middlewares,commands,processors,tasks,emails,auth,models}`, `P/client/components`, `P/shared`) following `plugins/webhooks/plugin.json`
- [X] T002 [P] Create `P/server/env.ts` declaring `DIRECTORY_SYNC_DISABLED` and `DIRECTORY_SYNC_CLOUD_ENABLED` (research R16) using the pattern of existing plugin env files
- [X] T003 [P] Create `P/shared/types.ts` with the provider list (labels and help-text keys), role precedence constants (admin > member > viewer > guest), and role-mapping entry types, using `DirectoryConnection.provider`, `DirectoryConnection.defaultRole` and `DirectoryConnection.roleMapping` from `data-model.md`
- [X] T004 Create `P/server/index.ts` registering the SCIM router (`Hook.API`), processors, tasks and email templates through `PluginManager`, mirroring `plugins/webhooks/server/index.ts` (registrations may start empty and are filled as modules land)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Persistence, SCIM request pipeline, role resolution and authorization used by every story

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Persistence

- [X] T005 Create migration `server/migrations/<timestamp>-create-directory-sync-tables.js` (via `yarn sequelize migration:create`) for `directory_connections`, `directory_tokens`, `directory_log_entries`, `directory_groups`, `directory_handover_items`, with the columns, uniqueness and indexes (including the trigram index on `searchText`) defined in `data-model.md` entities DirectoryConnection, DirectoryToken, DirectoryGroup, DirectoryLogEntry and DirectoryHandoverItem; create trigram indexes `CONCURRENTLY` in a separate migration if needed per AGENTS.md
- [X] T006 Create migration `server/migrations/<timestamp>-add-directory-sync-user-columns.js` adding `User.directoryExternalId` (partial unique index per team), `User.isDirectoryManaged`, `User.title`, `User.directoryManager` and the suspended-by-directory attribution column from `data-model.md` section User
- [X] T007 [P] Create `P/server/models/DirectoryConnection.ts` for `DirectoryConnection.teamId`, `.provider`, `.enabled`, `.defaultRole`, `.roleMapping` (replace the JSON value on update, never mutate in place), `.createdById`, `.lastRequestAt` per `data-model.md`
- [X] T008 [P] Create `P/server/models/DirectoryToken.ts` for `DirectoryToken.tokenHash`, `.prefix`, `.expiresAt`, `.createdById`, `.lastUsedAt` per `data-model.md`, with a static helper that generates `ols_<random>` tokens and hashes them with SHA-256 (research R3)
- [X] T009 [P] Create `P/server/models/DirectoryLogEntry.ts` for all `DirectoryLogEntry.*` fields in `data-model.md`
- [X] T010 [P] Create `P/server/models/DirectoryGroup.ts` for `DirectoryGroup.externalId` and `DirectoryGroup.displayName` per `data-model.md`
- [X] T011 [P] Create `P/server/models/DirectoryHandoverItem.ts` for `DirectoryHandoverItem.kind`, `.subjectId`, `.snapshot`, `.expiresAt`, `.reassignedToId`, `.lastNotifiedAt` per `data-model.md`
- [X] T012 Update `server/models/User.ts` with the new columns from T006 (`directoryExternalId`, `isDirectoryManaged`, `title`, `directoryManager`, suspended-by-directory), validating `User.directoryExternalId` and `User.title` per `data-model.md`; register all new models via the plugin in `P/server/index.ts`
- [X] T013 Add `isDirectorySyncEligible(team)` in `P/server/commands/eligibility.ts` implementing research R16 (self-hosted unless `DIRECTORY_SYNC_DISABLED`, cloud by plan plus rollout flag or `DIRECTORY_SYNC_CLOUD_ENABLED`)

### Authorization

- [X] T014 Create `server/policies/directoryConnection.ts` with `manageDirectorySync` (admin or `User.directoryManager`) and admin-only abilities for enable, disable, handover and grant-permission; register in `server/policies/index.ts`
- [X] T015 [P] Write `server/policies/directoryConnection.test.ts` covering admin, directory manager, plain member, and suspended or non-eligible cases

### SCIM pipeline

- [X] T016 [P] Create `P/server/api/scim/errors.ts` and `P/server/middlewares/scimErrors.ts` producing the SCIM error envelope (`urn:ietf:params:scim:api:messages:2.0:Error`, `scimType`, `status` as string) for 400, 401, 404, 409, 429 and 500
- [X] T017 Create `P/server/middlewares/scimAuth.ts`: parse bearer token, look up by SHA-256 hash with constant-time comparison, reject expired or revoked tokens and disabled connections, set the single `teamId` on context, update `DirectoryToken.lastUsedAt` and `DirectoryConnection.lastRequestAt` (FR-003, FR-006, R3)
- [X] T018 [P] Create `P/server/middlewares/scimRateLimit.ts` using `RateLimiter` keyed by token id at 50 points per second, returning a SCIM 429 (FR-007, R10)
- [X] T019 Create `P/server/lib/redact.ts` redacting `Authorization`, `Cookie` and `password` values to a marker (A6, FR-030) and extracting emails and external ids into a `searchText` string (R11)
- [X] T020 Create `P/server/tasks/DirectoryLogWriteTask.ts` and `P/server/middlewares/scimLogger.ts`: capture request and response (method, path, query, status, duration, headers, bodies), redact via T019, enqueue the write asynchronously and non-fatally so logging never alters the response, also recording auth failures attributable to a workspace (FR-029, FR-032, US6.5, R11)
- [X] T021 Create `P/server/api/scim/index.ts` wiring the `/scim/v2` router outside `/api` with middleware order scimLogger, scimErrors, scimAuth, scimRateLimit, a `application/scim+json` body parser and response content type, and one structured `Logger.info("directory-sync", …)` line per request (FR-039, R2, R17)
- [X] T022 [P] Create `P/server/api/scim/filter.ts`: hand-rolled parser accepting only `eq` on `userName`, `externalId`, `emails.value`, `displayName`, `id`; anything else throws the SCIM `invalidFilter` error (FR-002, R8)
- [X] T023 [P] Create `P/server/api/scim/listing.ts` with `startIndex`/`count` paging (count max 100), `attributes` and `excludedAttributes` handling, and the `ListResponse` envelope (FR-001, R8)
- [X] T024 [P] Create `P/server/api/scim/presenters.ts` presenting `User` and `Group` as SCIM resources (including `meta`, `externalId`, `emails`, `title`, `active`)
- [X] T025 [P] Create `P/server/commands/roleResolver.ts` with pure `resolveRole(explicit, groupIds, mapping, defaultRole)` using the precedence in `P/shared/types.ts` (FR-015, R4)
- [X] T026 [P] Write `P/server/api/scim/filter.test.ts`, `P/server/commands/roleResolver.test.ts` and `P/server/lib/redact.test.ts` (supported and unsupported filters; precedence and defaults; redaction of tokens, cookies, passwords plus `searchText` extraction)
- [X] T027 [P] Write `P/server/middlewares/scimAuth.test.ts` covering valid, unknown, expired, rotated-previous, disabled-connection and cross-workspace tokens, each answered in the SCIM error format

**Checkpoint**: Foundation ready. User story work can begin.

---

## Phase 3: User Story 1 - Connect a directory (Priority: P1) 🎯 MVP

**Goal**: An admin or directory manager enables Directory sync, generates a token and sees the first request in the log and Overview counts.

**Independent Test**: Enable Directory sync as an admin, generate a token, call `GET /scim/v2/ServiceProviderConfig` with it, and confirm the request is in the log within one second and Overview counts update.

### Tests for User Story 1

- [X] T028 [P] [US1] Write `P/server/api/directorySync.test.ts` for `directorySync.info`, `enable`, `disable`, `generateToken`, `update` (including token shown once, one-hour predecessor validity, disabled-connection revocation, non-eligible 404, non-manager 403)
- [X] T029 [P] [US1] Write `P/server/api/scim/discovery.test.ts` for ServiceProviderConfig, ResourceTypes and Schemas responses and for log entry creation on each

### Implementation for User Story 1

- [X] T030 [P] [US1] Create `P/server/commands/tokenRotator.ts`: generate a new current token and set the previous token's `DirectoryToken.expiresAt` to now plus one hour; at most one current token per connection (FR-034, R3)
- [X] T031 [P] [US1] Create `P/server/api/scim/discovery.ts` for `/ServiceProviderConfig`, `/ResourceTypes` and `/Schemas` (FR-001)
- [X] T032 [US1] Create `P/server/api/schema.ts` with Zod schemas for every `directorySync.*` request per `contracts/directory-sync-rpc.md`, validating `DirectoryConnection.provider`, `DirectoryConnection.defaultRole` and `DirectoryConnection.roleMapping` against `data-model.md`
- [X] T033 [US1] Create `P/server/api/directorySync.ts` with `info` (counts of people, groups, last request time, errors in 24 hours, connection address), `enable`, `disable` (deleting tokens, FR-035), `generateToken` and `update` for provider and default role, with policy checks from T014, eligibility from T013, `rateLimiter` and audit events with the acting user (FR-033, FR-037, FR-038)
- [X] T034 [P] [US1] Create `P/server/commands/systemActor.ts` providing the system actor attributed to the connection, used as the event actor for all SCIM-driven changes so they are audited (FR-038)
- [X] T035 [P] [US1] Create `app/models/DirectoryConnection.ts` and `app/stores/DirectoryConnectionsStore.ts`, registered in `app/stores/RootStore.ts`
- [X] T036 [US1] Create `P/client/Settings.tsx` with the Directory sync page shell and an Overview tab (counts, provider picker, enable/disable for admins, generate-token flow showing token and connection address once with copy actions) and register it in the plugin client config, hidden when not eligible (US1 scenarios 1, 2, 5)
- [X] T037 [US1] Expose the Directory sync settings entry for admins and directory managers in the settings sidebar (`app/hooks/useSettingsConfig.ts` or the repository's equivalent) using the `manageDirectorySync` ability

**Checkpoint**: A directory can be connected and tested end to end. MVP.

---

## Phase 4: User Story 2 - Joiners are ready on day one (Priority: P1)

**Goal**: Creating a person in the directory yields an account with role and groups, and a welcome email with a working **Get started** link.

**Independent Test**: `POST /scim/v2/Users` with a new email, confirm account, role and email; open the link from two browsers and land on `/home`.

### Tests for User Story 2

- [X] T038 [P] [US2] Write `P/server/commands/userProvisioner.test.ts` (new account, case-insensitive link of existing account, duplicate email 409, `userName` differing from primary email, duplicate external id, password ignored and never stored or logged)
- [X] T039 [P] [US2] Write `P/server/api/scim/users.test.ts` for GET by id, list with filter and paging, POST, PUT, PATCH (non-delete cases) and unknown id 404
- [X] T040 [P] [US2] Write `P/server/auth/welcome.test.ts` (valid reuse across devices, expired after 7 days, suspended, email changed, `jwtSecret` rotated, SSO-only workspace)

### Implementation for User Story 2

- [X] T041 [P] [US2] Create `P/server/api/scim/patch.ts` applying PatchOp `add`, `replace` and `remove` with provider quirks: string booleans, pathless object values, first email primary when type is absent (FR-005, R6a)
- [X] T042 [US2] Create `P/server/commands/userProvisioner.ts`: match by email case-insensitively then create or link, set `User.directoryExternalId` and `isDirectoryManaged`, require `userName` equal to the primary email, update name, `User.title` and photo (via `AvatarProcessor`) and resolve the role with `roleResolver`, all in one transaction (FR-008 to FR-010, FR-014)
- [X] T043 [US2] Create `P/server/api/scim/users.ts` with GET by id, list (using filter, listing, presenters), POST, PUT and PATCH, accepting and discarding `password`; responses show the final state (FR-001, FR-005, FR-014)
- [X] T044 [P] [US2] Create `P/server/emails/DirectoryWelcomeEmail.ts` with a heading prop and **Get started** button, including its template component, registered through `Hook.EmailTemplate` (FR-021, FR-024)
- [X] T045 [US2] Create `P/server/auth/welcome.ts` (`GET /auth/directory.welcome`) issuing and verifying a 7-day `directory-welcome` JWT signed with `user.jwtSecret`, refusing suspended users and email mismatch, creating a session through the existing sign-in helper and redirecting to `/home` (FR-022, FR-023, R7)
- [X] T046 [US2] Send the welcome email from `userProvisioner` via `afterCommit` with non-fatal scheduling (FR-021, AGENTS.md)
- [X] T047 [P] [US2] Add replay fixtures `P/server/api/scim/__fixtures__/{okta,entra,jumpcloud,onelogin}.json` for create flows and a replay test `P/server/api/scim/providers.test.ts` (string `active`, pathless PATCH, email without type)
- [X] T048 [US2] Verify existing SSO sign-in still links the SSO identity for a directory-created user (US2 scenario 5) with a test in `P/server/auth/welcome.test.ts` or the relevant `plugins/*/server/auth` test

**Checkpoint**: Joiners work independently of leaver and group flows.

---

## Phase 5: User Story 3 - Leavers are out in one step (Priority: P1)

**Goal**: Deactivation suspends the account and ends every kind of access within 60 seconds, without deleting content.

**Independent Test**: Deactivate a signed-in person with an API key; web session, live editing and key all stop, and the member list shows "Suspended by <provider>".

### Tests for User Story 3

- [X] T049 [P] [US3] Write `P/server/commands/userDeactivator.test.ts` (active false via PATCH, PUT, DELETE; idempotent delete of suspended; 404 for unknown; reactivation unsuspends and sends welcome; last active admin refused with logged error)
- [X] T050 [P] [US3] Write `P/server/processors/DirectoryUserProcessor.test.ts` (`jwtSecret` rotated, API key and OAuth authentication rejected for suspended owner, handover items created before OAuth authentications are deleted)

### Implementation for User Story 3

- [X] T051 [US3] Create `P/server/commands/userDeactivator.ts` suspending (setting the suspended-by-directory attribution) and unsuspending in a transaction; refuse the last active admin (A8, FR-004, FR-012, FR-013)
- [X] T052 [US3] Add DELETE and the `active=false`, PUT-with-inactive and unassignment paths to `P/server/api/scim/users.ts` and `P/server/api/scim/patch.ts` using `userDeactivator`; reactivation sends the welcome email (FR-012, FR-021)
- [X] T053 [US3] Create `P/server/processors/DirectoryUserProcessor.ts` on `users.suspend`: rotate `jwtSecret`, drop collaboration and websocket connections through the existing processors, and create `DirectoryHandoverItem` rows for each API key and OAuth authentication before `UserSuspendedProcessor` removes them (FR-025, R6, A1)
- [X] T054 [US3] Reject suspended owners in API-key and OAuth authentication checks in `server/middlewares/authentication.ts` (FR-025, R6)
- [X] T055 [P] [US3] Show "Suspended by <provider>" and time in the Members list in `app/scenes/Settings/Members` (FR-013)
- [X] T056 [US3] Record time-to-suspension metric from request to `users.suspend` completion (FR-039, R17)

**Checkpoint**: Leavers lose access end to end.

---

## Phase 6: User Story 4 - Roles and groups come from the directory (Priority: P1)

**Goal**: Pushed groups become read-only Outline groups, and roles derive from explicit role, mapping or default, re-evaluated automatically.

**Independent Test**: Map "Outline-Admins" to Admin, push the group with a member, confirm admin; remove and confirm default role.

### Tests for User Story 4

- [X] T057 [P] [US4] Write `P/server/commands/groupSyncer.test.ts` (create, rename, 255-character truncation, membership atomicity with 1,000 members, rollback on failure, re-evaluation on join and leave)
- [X] T058 [P] [US4] Write `P/server/api/scim/groups.test.ts` for list, filter by `displayName` and `id`, POST, PUT, PATCH, DELETE
- [X] T059 [P] [US4] Write `P/server/tasks/DirectoryRoleReevaluationTask.test.ts` (mapping change, default change, highest role wins, last-admin protection) and extend `server/routes/api/users/users.test.ts` and `server/routes/api/groups/groups.test.ts` for read-only enforcement

### Implementation for User Story 4

- [X] T060 [US4] Create `P/server/commands/groupSyncer.ts` creating and updating groups with their `DirectoryGroup` link (`DirectoryGroup.externalId`, `DirectoryGroup.displayName`, group name truncated per A10) and applying membership with bulk `GroupUser` operations in one transaction (FR-018, FR-019, R5)
- [X] T061 [US4] Create `P/server/api/scim/groups.ts` with GET, list, POST, PUT, PATCH and DELETE (unlink and remove) using `groupSyncer`, filter, listing and presenters (FR-001, FR-018)
- [X] T062 [US4] Create `P/server/processors/DirectoryRoleProcessor.ts` re-evaluating a person's role after group membership events using `resolveRole`, honouring last-admin protection (FR-015, A8, R4)
- [X] T063 [US4] Create `P/server/tasks/DirectoryRoleReevaluationTask.ts` running in batches so every directory-managed person is re-evaluated within one minute (FR-016, R4); enqueue from `directorySync.update` via `afterCommit` in `P/server/api/directorySync.ts`
- [X] T064 [US4] Extend `directorySync.update` in `P/server/api/directorySync.ts` with `roleMapping` handling: reject Admin-granting entries from non-admins with 403 while preserving existing admin entries, replace the JSON value as a whole (FR-020, A7)
- [X] T065 [P] [US4] Guard `server/models/Group.ts` and `server/routes/api/groups/groups.ts` (`update`, `add_user`, `remove_user`, `delete`) against directory-linked groups (FR-018)
- [X] T066 [P] [US4] Guard `server/routes/api/users/users.ts` (`users.update`, `users.updateRole`, email and profile routes) against changes to `name`, `email` and `role` of managed users per `data-model.md` section User (FR-017)
- [X] T067 [P] [US4] Add `isDirectoryManaged`, `directoryProvider`, `title` and `directoryManager` to the user presenter in `server/presenters/user.ts` with the visibility rules of A11
- [X] T068 [US4] Make name, email and role read-only with a "Managed by <provider>" label in `app/scenes/Settings/Members` and show group read-only state in the Groups UI (FR-017, FR-018)
- [X] T069 [US4] Add a Settings tab in `P/client/Settings.tsx` for default role and group-to-role mapping with admin-only Admin option for non-admins disabled (FR-020)

**Checkpoint**: Roles and groups driven by the directory.

---

## Phase 7: User Story 5 - Helpdesk runs it without being admin (Priority: P2)

**Goal**: An admin grants or revokes the directory manager permission and that member sees only Directory sync.

**Independent Test**: Grant to a plain member, confirm only Directory sync is reachable; revoke, access ends.

### Tests for User Story 5

- [X] T070 [P] [US5] Write tests in `server/routes/api/users/users.test.ts` for `users.updateDirectoryManager` (admin only, manager cannot grant, immediate revocation) and in `P/server/api/directorySync.test.ts` for manager access to token, update and log but not enable or disable

### Implementation for User Story 5

- [X] T071 [US5] Add `users.updateDirectoryManager` in `server/routes/api/users/users.ts` with schema in `server/routes/api/users/schema.ts`, admin-only, audited (R13, FR-033, FR-038)
- [X] T072 [US5] Ensure `server/policies/user.ts` and `directoryConnection.ts` read the database user so revocation applies on the next request (R13)
- [X] T073 [P] [US5] Add the "Allow manage directory sync" and removal actions to the Members row menu in `app/scenes/Settings/Members` (admins only)
- [X] T074 [US5] Limit the settings sidebar for directory managers to the Directory sync page only in `app/hooks/useSettingsConfig.ts` and the settings route guards (US5 scenario 1, SC-006)

**Checkpoint**: Helpdesk members can operate the connection.

---

## Phase 8: User Story 6 - Troubleshoot with the sync log (Priority: P2)

**Goal**: Browse, filter, inspect and download the redacted log, with 30-day retention.

**Independent Test**: Send a failing request, filter by 4xx and by email, open the entry, download, compare contents.

### Tests for User Story 6

- [X] T075 [P] [US6] Write `P/server/api/directorySync.log.test.ts` for `log` filters (status, method, resource, `query` over `searchText`), `logEntry`, `logDownload` shape parity, redaction of stored entries, non-manager 403, logging failure not affecting the SCIM response
- [X] T076 [P] [US6] Write `P/server/tasks/CleanupDirectoryLogTask.test.ts` (entries older than 30 days removed, newer kept)

### Implementation for User Story 6

- [X] T077 [US6] Create `P/server/presenters/logEntry.ts` as the single presenter shared by the screen and the download (FR-031)
- [X] T078 [US6] Add `log`, `logEntry` and `logDownload` to `P/server/api/directorySync.ts` with lower rate limits, always filtering on `teamId`; `logDownload` streams JSON using the presenter (FR-031, R11)
- [X] T079 [P] [US6] Create `P/server/tasks/CleanupDirectoryLogTask.ts` scheduled daily, deleting entries older than 30 days in batches (FR-032)
- [X] T080 [P] [US6] Create `app/models/DirectoryLogEntry.ts` and `app/stores/DirectoryLogEntriesStore.ts`, registered in `app/stores/RootStore.ts`
- [X] T081 [US6] Add the Log tab in `P/client/Settings.tsx` with filters, paginated list, entry detail (request and response) and Download; components in `P/client/components/`

**Checkpoint**: Failed syncs can be diagnosed from the settings area.

---

## Phase 9: User Story 7 - Several workspaces (Priority: P2)

**Goal**: Deactivation, reactivation and profile changes propagate to safely linked accounts in other workspaces; roles and groups never do.

**Independent Test**: Two teams with a shared allowed domain, both enabled and linked by the same external id; deactivate in A, both suspended; role change in A leaves B unchanged.

### Tests for User Story 7

- [X] T082 [P] [US7] Write `P/server/commands/crossWorkspace.test.ts` (shared domain plus enabled plus same email and same `User.directoryExternalId` required; no link means no effect; sync off means untouched; roles and groups not propagated; foreign id resolves to local account or 404 without leaking foreign data)

### Implementation for User Story 7

- [X] T083 [US7] Create `P/server/commands/crossWorkspace.ts` finding eligible teams (Directory sync on, shared allowed domain, same email already linked to the same `User.directoryExternalId`) and applying suspend, unsuspend and profile updates there (FR-027, A3, R12)
- [X] T084 [US7] Call `crossWorkspace` from `userDeactivator` and `userProvisioner` for deactivation, reactivation and profile changes (name, email, `User.title`, photo) only
- [X] T085 [US7] Add foreign-id resolution to `P/server/api/scim/users.ts` lookup by id: map another workspace's account id to the connected workspace's account by email and external id, else 404 (FR-028, US7.5)

**Checkpoint**: Multi-workspace behaviour is safe and limited.

---

## Phase 10: User Story 8 - Provider quirks and scale (Priority: P2)

**Goal**: All four providers validate without custom setup, and large directories are served quickly with isolated caching and rate limiting.

**Independent Test**: Replay provider fixtures; repeat an identical list query and observe a cache hit; exceed 50 requests per second and observe 429.

### Tests for User Story 8

- [X] T086 [P] [US8] Extend `P/server/api/scim/providers.test.ts` and the fixtures in `P/server/api/scim/__fixtures__/` with the Entra pathless PATCH, OneLogin missing email type, JumpCloud full-replace deactivation, Okta string booleans, and unsupported filter returning `invalidFilter`
- [X] T087 [P] [US8] Write `P/server/api/scim/cache.test.ts` (same query hits cache, any write bumps version, two teams never share keys or results) and a rate-limit test in `P/server/middlewares/scimRateLimit.test.ts` (51st request in a second gets 429)

### Implementation for User Story 8

- [X] T088 [US8] Create `P/server/api/scim/cache.ts` caching list responses in `Redis.ephemeralClient` under `directory:{teamId}:{resource}:v{version}:{queryHash}` with a 10-minute TTL and a per-team, per-resource version counter taken from the token's team only (FR-040, R9)
- [X] T089 [US8] Use the cache in the list handlers of `P/server/api/scim/users.ts` and `P/server/api/scim/groups.ts` and bump the version on every directory write (US8.6)
- [X] T090 [US8] Record cache hit rate, latency and request counts by status and provider in `P/server/middlewares/scimLogger.ts` through the existing metrics helper (FR-039, R17)
- [X] T091 [P] [US8] Add a Vitest performance test in `P/server/api/scim/users.perf.test.ts` asserting repeated lookups on a 9,000-user fixture meet the SC-007 target

**Checkpoint**: Provider conformance and scale targets covered.

---

## Phase 11: User Story 9 - Email changes and handover reporting (Priority: P3)

**Goal**: Email changes notify the new address, and admins receive a daily handover digest with a working Reassign.

**Independent Test**: PATCH an email and see the message; deactivate a person with a key, run the digest, Reassign.

### Tests for User Story 9

- [X] T092 [P] [US9] Write `P/server/emails/DirectoryWelcomeEmail.test.ts` for the email-change variant (heading "Your Outline sign-in email changed", working sign-in button, no mail to the old address unless existing product behaviour sends one)
- [X] T093 [P] [US9] Write `P/server/tasks/HandoverDigestTask.test.ts` and reassign tests in `P/server/api/directorySync.test.ts` (open items under 14 days listed, expired dropped, reassigned item works for the new owner)

### Implementation for User Story 9

- [X] T094 [US9] Handle email change in `P/server/commands/userProvisioner.ts`: apply immediately, enforce uniqueness, and send the email-change variant of `DirectoryWelcomeEmail` to the new address via `afterCommit` (FR-011, FR-024, R14)
- [X] T095 [P] [US9] Create `P/server/emails/HandoverDigestEmail.ts` with a **Reassign** link per item
- [X] T096 [US9] Create `P/server/tasks/HandoverDigestTask.ts` running daily, grouping open items by team, emailing admins and updating `DirectoryHandoverItem.lastNotifiedAt`, and purging items past `DirectoryHandoverItem.expiresAt` (FR-026, R15)
- [X] T097 [US9] Add `handoverItems` and `reassign` to `P/server/api/directorySync.ts` (admin only) moving the API key or OAuth authentication to the new owner and setting `DirectoryHandoverItem.reassignedToId`
- [X] T098 [P] [US9] Add handover items to the Overview tab in `P/client/Settings.tsx` for admins with a Reassign action

**Checkpoint**: All user stories complete.

---

## Phase 12: Polish & Cross-Cutting Concerns

- [X] T099 [P] Run `yarn lint`, `yarn format` and `yarn tsc` and fix findings across `plugins/directorysync/`, `server/` and `app/`
- [X] T100 [P] Audit all queries in `plugins/directorysync/` for a `teamId` filter and add a cross-workspace isolation test covering users, groups, cache and log (SC-008)
- [X] T101 [P] Confirm no stored log entry, server log line or error report contains a bearer token or password (SC-009) with a test in `P/server/middlewares/scimLogger.test.ts`
- [X] T102 Run the manual scenarios in `specs/001-directory-sync/quickstart.md` and fix any gaps
- [X] T103 Run `yarn test plugins/directorysync` and `yarn test server/policies/directoryConnection.test.ts` and confirm all pass

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Stories (Phases 3 to 11)**: Depend on Foundational. Priority order: US1, US2, US3, US4 (P1), then US5, US6, US7, US8 (P2), then US9 (P3).
- **Polish (Phase 12)**: Depends on the stories being delivered.

### User Story Dependencies

- **US1**: After Foundational. No story dependencies.
- **US2**: After Foundational. Uses US1 only for obtaining a token (tests may create tokens directly).
- **US3**: After Foundational. Shares `users.ts` with US2, so it follows T043.
- **US4**: After Foundational. `directorySync.update` (T064) extends T033 from US1.
- **US5**: After Foundational. Settings UI work follows T036 and T037.
- **US6**: After Foundational. Extends `directorySync.ts` from US1.
- **US7**: Follows US2 and US3 (hooks into `userProvisioner` and `userDeactivator`).
- **US8**: Follows US2 and US4 (cache wraps their list handlers).
- **US9**: Follows US2 and US3 (email change in `userProvisioner`, handover items from T053).

### Within Each Story

- Tests are written first and must fail before implementation
- Models, then commands, then endpoints, then UI
- Tasks editing the same file (`users.ts`, `groups.ts`, `directorySync.ts`, `Settings.tsx`) are not parallel

### Parallel Opportunities

- Phase 1: T002 and T003
- Phase 2: model tasks T007 to T011, and T015, T016, T018, T022 to T027
- Within each story, all tasks marked [P] touch different files
- After Foundational, US1 to US4 can be staffed in parallel, merging at the shared files noted above

---

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "Write P/server/api/directorySync.test.ts"
Task: "Write P/server/api/scim/discovery.test.ts"

# Independent modules together:
Task: "Create P/server/commands/tokenRotator.ts"
Task: "Create P/server/api/scim/discovery.ts"
Task: "Create app/models/DirectoryConnection.ts and app/stores/DirectoryConnectionsStore.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2
2. Complete Phase 3 (US1)
3. **Stop and validate**: token, connection address, discovery request, log entry, Overview counts
4. Demo

### Incremental Delivery

1. Setup and Foundational
2. US1 (connect), then US2 (joiners), US3 (leavers), US4 (roles and groups). These four P1 stories together are the minimum for a release that design partners can use.
3. US5 to US8 (P2), then US9 (P3)
4. Polish

### Parallel Team Strategy

After Foundational: one developer on US1 plus US5/US6 (settings RPC and UI), one on US2 plus US3 (users), one on US4 plus US8 (groups, cache), then US7 and US9 once users are done.

---

## Notes

- [P] tasks touch different files and have no dependencies on incomplete tasks
- Directory writes use a system actor attributed to the connection for audit (FR-038); settings changes use the acting user
- Commit after each task or logical group

### Implementation notes (decisions made while implementing)

- Models live in `server/models/` (not `plugins/directorysync/server/models`) because `server/storage/database.ts` only loads that directory.
- The welcome email template is `DirectoryWelcomeEmail.tsx` (JSX), not `.ts`.
- Handover items are created in `deactivateUser` in the same transaction as the suspension; `DirectoryUserProcessor` creates any that are missing, idempotently.
- API keys and OAuth authentications of directory-suspended people are kept (not deleted) so they can be reassigned; they are rejected while the owner is suspended (T054 was already satisfied by `authentication.ts`).
- A `Hook.Mount` was added to the server `PluginManager` so a plugin can mount a Koa app (`/scim/v2`, `/auth/directory.welcome`) outside `/api`.
- `users.list` and `users.info` carry `directoryProvider`; directory linked groups are presented as `externalGroup` with provider `directory` so the existing read-only UI applies.
- T102: the quickstart scenarios were covered through the automated tests (SCIM, RPC, welcome link, handover, log, cache, rate limit, isolation) rather than a manual run against a real identity provider.
