---

description: "Task list for Directory Sync (SCIM 2.0 provisioning)"
---

# Tasks: Directory Sync (SCIM 2.0 provisioning)

**Input**: Design documents from `/specs/001-scim-directory-sync/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/scim-api.md, contracts/management-api.md, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but plan.md names specific test files as the enforcement point of its security properties, research.md lists behaviors that must be verified "each with a test" (R6, R12), quickstart.md lists the test files that must pass, and `AGENTS.md` requires collocated tests for business logic. Tests are collocated `.test.ts` files; no test directory is added. A server test that uses `vi.mock` or `vi.resetModules` starts with `// @vitest-isolate true`.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Existing monorepo: `server/`, `app/`, `shared/`, `plugins/` at the repository root (plan.md, "Project Structure").
- Migrations are generated with `yarn sequelize migration:create --name=<name>`; the file is `server/migrations/<timestamp>-<name>.js`. Tasks name the `<name>` part.
- Field constraints are defined once, in [data-model.md](./data-model.md). A task that says "per data-model.md `Entity.field`" takes type, nullability, default, uniqueness, foreign-key behavior, allowed values and indexes from that definition and does not repeat them.
- Decision references R1 to R20 point at [research.md](./research.md); FR and SC numbers point at [spec.md](./spec.md).
- Repository rules in `AGENTS.md` apply to every task: no `any`, JSDoc on every exported member, exports at the top of the file, thin routes, presenters, policies, no manually added translation strings, no new Markdown files outside `specs/`.

## Decisions made while generating tasks

Nobody was available to answer questions. These choices were made here and can be reversed without restructuring the list.

- **Order of the three P1 stories**: US2 (connect), then US3 (joiners), then US1 (leavers). All three are P1 in spec.md; US1's independent test needs a connected directory and a provisioned person, so it is built last of the three. This is plan.md's delivery order.
- **Where plan.md's "Foundation" step went**: schema, models, helpers, the SCIM mount with authentication, rate limiting, error handling and the sync log writer are in Phase 2. The management endpoints `directorySync.info` / `enable` / `disable` / `update` / `rotate_token` and the discovery documents are in US2, because they are what US2 delivers and no other story needs them in order to be tested (tests build a connection with a factory).
- **Entities used by one story are created in that story**: `DirectoryHandoverItem` (US1), `DirectoryRoleMapping` (US4), `DirectoryWorkspaceLink` (US9). Everything else is in Phase 2.
- **US4 before US5**: role mappings refer to pushed groups, so the `directory_groups` and `directory_group_members` tables are in Phase 2. US4 tests seed them with factories; the SCIM Groups endpoints that fill them arrive in US5.
- **`CleanupDirectoryLinksTask`**: plan.md lists it without a description. It is taken to delete expired welcome links (US3) and expired pending workspace link requests (US9).
- **`AuthenticationType`** lives in `shared/types/auth.ts` and `TeamFlag` in `server/models/Team.ts` in this repository; tasks use those paths rather than `server/types.ts`.
- **Endpoint names** follow contracts/management-api.md (`directorySync.links.request`, `directorySync.handover.dismiss`). Audit event names follow research R12 (`directorySync.link_request`, and so on).
- **Open items are implemented as planned**: the Viewer fallback (R11 point 3) and the linked-workspace skip rule (R15) are marked "Needs confirmation" in research.md, and the spec's ten departures from the PRD are unconfirmed. Each is confined to the single task noted below so that a reversal stays local.

## Decisions made during implementation

Nobody was available to answer questions. These choices were made while the tasks were carried out.

- **Sync log notes (T011, T141)**: `directory_sync_logs` has a `notes` JSONB column that data-model.md does not list. T141 asks for "a note in the sync log entry" when a linked workspace is skipped, and no listed column could hold it. The entry presenter returns it as `notes`.
- **`directorySync.role_skip` event (T091)**: the audit event T091 asks for when re-evaluation skips a last admin had no name in T006. `directorySync.role_skip` was added to the event types and to `AUDIT_EVENTS`.
- **Address over the failed-authentication limit (T022, T027)**: such an address gets 429 without a query unless it presents a token of the right shape, in which case the token is looked up, so a valid token from that address still succeeds as T027 requires. Its further failures are answered 429 and not counted again.
- **Welcome link issuing (T060)**: lives in `server/commands/directoryWelcomeLinkIssuer.ts`, re-exported from `directoryUserProvisioner.ts`, because the activator needs it too and the two commands import each other otherwise.
- **Handover items (T070)**: one item per API key and one per application authorization, as T064 states.
- **Linked-workspace skip (T141)**: the protections of a linked workspace (last admin, Admin email, address in use) are checked before anything is written there rather than by catching errors in a savepoint. All workspaces in scope are under the `users:<teamId>` lock for the whole request, so the check cannot go stale, and after-commit work is never attached to a savepoint.
- **Managed marker in linked workspaces (T141)**: an account in a linked workspace is marked managed by the calling connection only when no connection manages it yet.
- **Strictness of fan-out (T141)**: the account a request addresses and the account in the connected workspace refuse the request; every other account in scope is skipped with an audit event and a note.
- **Linking on POST (T055)**: linking an existing account applies name, title, photo, identifier and role to that account only. Creation and linking are never fanned out; later updates are.
- **Policies (T020)**: besides `manageDirectorySync`, the team has `administerDirectorySync` (admin-only actions) and `linkDirectoryWorkspaces` (admin and cloud only).
- **`directorySync.info` before the feature was ever turned on**: answers with `id: null` and `enabled: false` rather than an error, so the settings screen can render.
- **Turning on again (T033)**: `directorySync.enable` marks the groups the connection pushed earlier as directory-managed again; people are marked again by the next request the directory makes for them.
- **Directory fields on the user presentation (T079, T093, T113)**: returned with details, which this repository gives to admins and to the person themselves. `title` is part of the public profile.
- **Passkey sign-in (T074)**: not changed. The existing `signIn` helper already refuses a suspended person. The OAuth refresh-token and authorization-code grants did not check suspension and now do.
- **Photo import (T129)**: reuses `UploadUserAvatarTask` unchanged, including its existing safeguards.
- **Hidden feature (T026, T027)**: with `DIRECTORY_SYNC_ENABLED=false` the mount does not exist, so each path answers exactly as a path that was never mounted. For `POST`, `PUT`, `PATCH` and `DELETE` that is 404. For `GET` this installation serves the web application shell for any unknown path, and `/scim/v2` now does the same; the test asserts the answers are identical to those of a never-mounted path.
- **Directory field hook (T112)**: `User.normalizeDirectoryFields` runs before create and before update, not before validation, because Sequelize only persists hook changes made at that point. A test found the cleared permission was not being written.
- **`groups.deleteAll` (T100)**: skips groups pushed by a connected directory instead of refusing the whole call, so removing a sign-in provider's groups still works.
- **Bulk marker updates (T033, T036)**: the bulk `Group.update` calls in `directorySync.enable` and `directorySync.disable` skip model validation, because the unique-name validator cannot run without an instance and only the marker is written.
- **Events without an address**: `Model.insertEvent` no longer warns about a missing IP for directory changes and does not read `id` on join models, which threw for `GroupUser` in the re-evaluation task.
- **Members table (T079, T113)**: the role cell wraps, and a person suspended by the directory shows the suspension badge without the separate managed badge, because the row has a fixed height and the badges were clipped in the running app.
- **Group menu (T093)**: the internal `scim:` identifier of a pushed group is not shown in the group menu.
- **Not completed**: T148 is left unmarked because it is only partly done. Scenarios 1 to 6 were run against a local self-hosted instance and what failed was fixed; the "email sign-in off" step of scenario 2 and scenario 7 (linked workspaces, cloud only) were not run, and scenario 7 is covered by automated tests only. T149 (load scenario) and T150 (IdP validators, which need IdP tenants and a public instance) were not run.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Shared types, settings and limits that every later task imports

- [X] T001 [P] Add `DirectoryProvider` and `SuspensionSource` enums in a new `shared/types/directory.ts` exported from `shared/types/index.ts`, with the values in data-model.md `DirectoryConnection.provider` and `User.suspensionSource`
- [X] T002 [P] Add `PlanFeature.DirectorySync` in `shared/types/plans.ts` and confirm in `shared/utils/PlanHelper.ts` that only Business and Enterprise receive it (R2); add `AuthenticationType.DIRECTORY = "directory"` in `shared/types/auth.ts`
- [X] T003 [P] Add `TeamPreference.DirectoryAdminAssignment` in `shared/types/team.ts` with default `false` in `TeamPreferenceDefaults` in `shared/constants.ts`, and `TeamFlag.DirectorySync` in `server/models/Team.ts` (data-model.md "Shared types")
- [X] T004 [P] Add `DIRECTORY_SYNC_ENABLED` (default true) and `DIRECTORY_SYNC_GENERAL_AVAILABILITY` (default false) to `server/env.ts` with validation and public/private exposure as R2 requires, and document both in `.env.sample`
- [X] T005 [P] Add `DirectorySyncValidation` to `shared/validations.ts`: token prefix `ol_scim_` and random length 40 (R3), list default 100 and maximum 200, maximum 1,000 member values per request, 2 MB request body, 256 KB stored body cap, and the string lengths of data-model.md `DirectoryGroup.displayName`, `DirectoryGroup.externalId`, `User.scimExternalId` and `User.title`
- [X] T006 Add the directory event names (`directorySync.enable`, `.disable`, `.update`, `.rotate_token`, `.add_manager`, `.remove_manager`, `.link_request`, `.link_approve`, `.link_remove`, `.mapping_create`, `.mapping_update`, `.mapping_delete`, `.link_skip`) to the event types in `server/types.ts` and to `AUDIT_EVENTS` in `shared/utils/EventHelper.ts` (R12, FR-051)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, token handling, the authenticated `/scim/v2` mount, directory-attributed audit events and the base policy

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema and models

- [X] T007 Create migration `create-directory-connections` and model `server/models/DirectoryConnection.ts` per data-model.md `DirectoryConnection.id`, `DirectoryConnection.teamId`, `DirectoryConnection.enabled`, `DirectoryConnection.provider`, `DirectoryConnection.tokenHash`, `DirectoryConnection.tokenLast4`, `DirectoryConnection.tokenCreatedById`, `DirectoryConnection.tokenCreatedAt`, `DirectoryConnection.tokenOwnerAlertSentAt`, `DirectoryConnection.previousTokenHash`, `DirectoryConnection.previousTokenExpiresAt`, `DirectoryConnection.defaultRole`, `DirectoryConnection.lastRequestAt`, `DirectoryConnection.createdAt` and `DirectoryConnection.updatedAt`; mark both hash columns `@SkipChangeset` (data-model.md `directory_connections` "Rules")
- [X] T008 Create migration `add-directory-columns-to-users` (columns) and a second, non-transactional migration `add-directory-indexes-to-users` (the three indexes, `CONCURRENTLY`), and add the attributes to `server/models/User.ts` per data-model.md `User.scimExternalId`, `User.directoryConnectionId`, `User.directoryRole`, `User.directoryManager`, `User.suspensionSource` and `User.title`, including the two model validations listed under data-model.md `users` "Validation" (depends on T007)
- [X] T009 [P] Create migration `add-directory-columns-to-groups` (column and nullability changes, with the `groups.directoryConnectionId` index created concurrently in a separate non-transactional migration) and update `server/models/Group.ts` and `server/models/GroupUser.ts` per data-model.md `Group.directoryConnectionId`, `Group.createdById`, `Group.externalId` and `GroupUser.createdById`; fix every caller that assumed a non-null creator, including `server/presenters/group.ts` (depends on T007)
- [X] T010 [P] Create migration `create-directory-groups` and models `server/models/DirectoryGroup.ts` and `server/models/DirectoryGroupMember.ts` per data-model.md `DirectoryGroup.id`, `DirectoryGroup.directoryConnectionId`, `DirectoryGroup.teamId`, `DirectoryGroup.groupId`, `DirectoryGroup.externalId`, `DirectoryGroup.displayName`, `DirectoryGroup.createdAt`, `DirectoryGroup.updatedAt`, `DirectoryGroupMember.directoryGroupId`, `DirectoryGroupMember.userId` and `DirectoryGroupMember.createdAt`, with the two unique indexes of `directory_groups` and the `(userId)` index of `directory_group_members` (depends on T007)
- [X] T011 [P] Create migration `create-directory-sync-logs` and model `server/models/DirectorySyncLog.ts` (no `updatedAt`) per data-model.md `DirectorySyncLog.id`, `DirectorySyncLog.teamId`, `DirectorySyncLog.directoryConnectionId`, `DirectorySyncLog.method`, `DirectorySyncLog.path`, `DirectorySyncLog.query`, `DirectorySyncLog.resourceType`, `DirectorySyncLog.status`, `DirectorySyncLog.durationMs`, `DirectorySyncLog.requestHeaders`, `DirectorySyncLog.requestBody`, `DirectorySyncLog.responseBody`, `DirectorySyncLog.searchTerms` and `DirectorySyncLog.createdAt`, with its three indexes (depends on T007)
- [X] T012 [P] Create migration `create-directory-welcome-links` and model `server/models/DirectoryWelcomeLink.ts` per data-model.md `DirectoryWelcomeLink.id`, `DirectoryWelcomeLink.userId`, `DirectoryWelcomeLink.teamId`, `DirectoryWelcomeLink.email`, `DirectoryWelcomeLink.tokenHash`, `DirectoryWelcomeLink.expiresAt`, `DirectoryWelcomeLink.consumedAt` and `DirectoryWelcomeLink.createdAt` (depends on T007)
- [X] T013 Register the models from T007 and T010 to T012 in `server/models/index.ts` and add factories `buildDirectoryConnection` (returns the model and the plain token), `buildDirectoryGroup`, `buildDirectoryGroupMember`, `buildDirectorySyncLog` and `buildDirectoryWelcomeLink` to `server/test/factories.ts`

### Token, availability and scope

- [X] T014 Implement `server/utils/DirectorySyncHelper.ts` with `isAvailable(team)` (R2), `generateToken()`, `hashToken()`, `isTokenShaped()` (prefix and length check without a query) and `last4()` (R3), with tests in `server/utils/DirectorySyncHelper.test.ts` covering self-hosted with and without `DIRECTORY_SYNC_ENABLED=false`, cloud with and without the entitlement, the rollout flag and `DIRECTORY_SYNC_GENERAL_AVAILABILITY`
- [X] T015 [P] Add tests to `server/middlewares/authentication.test.ts` proving that a value from `DirectorySyncHelper.generateToken()` is rejected by `ApiKey.match`, OAuth access-token matching and JWT parsing, so that it never authenticates on `/api`, `/mcp` or the collaboration server (R3, plan.md "Security properties")
- [X] T016 Implement `server/utils/DirectoryScope.ts`: built from a connection, holds the connected workspace id and an (initially empty) list of linked workspace ids, and is the only loader handlers use for people and groups (by id, by lowercased email, by `scimExternalId`, by `directory_groups` row of the calling connection); an id outside the scope yields the same not-found error as an unknown id; row loads for update use `LOCK.NO_KEY_UPDATE` with `lock.of` set to the target model; tests in `server/utils/DirectoryScope.test.ts` (R10, R15)

### Directory as an actor in the audit trail

- [X] T017 Add a directory actor context to `server/context.ts` (no user, `authType = AuthenticationType.DIRECTORY`, connection id, request ip) and make `insertEvent` in `server/models/base/Model.ts` write `actorId = null`, `authType = "directory"` and `data.directoryConnectionId` for it (R12, data-model.md `events`); tests in `server/models/base/Model.test.ts`
- [X] T018 Audit and fix null-actor handling, with one test per processor that receives a `users.*` or `groups.*` event without `actorId`: `server/queues/processors/NotificationsProcessor.ts`, `server/queues/processors/WebsocketsProcessor.ts`, `server/queues/processors/UserDemotedProcessor.ts`, `server/queues/processors/AvatarProcessor.ts` and `plugins/webhooks/server/processors/WebhookProcessor.ts` (R12; must be complete before any directory-attributed event is emitted)
- [X] T019 Include directory-attributed events in `server/routes/api/events/events.ts` (null actor allowed only when `authType` is `directory`) and return `actor: null` for them from `server/presenters/event.ts`; make `app/models/Event.ts` and `app/scenes/Document/components/History/EventListItem.tsx` tolerate a null actor and show “Directory sync”; tests in `server/routes/api/events/events.test.ts` (FR-051)

### Base policy

- [X] T020 Create `server/policies/directorySync.ts` with `canManageDirectorySync(actor, team)` (available, and admin or active Member with data-model.md `User.directoryManager`) and abilities on `DirectoryConnection`; add the team ability `manageDirectorySync` in `server/policies/team.ts`; register in `server/policies/index.ts`; start `server/policies/directorySync.test.ts` with admin, manager, plain member, viewer, guest, suspended and unavailable cases (R16)

### SCIM mount

- [X] T021 [P] Implement `server/routes/scim/middlewares/scimErrorHandler.ts` and the SCIM error constructors it needs (status, `scimType`, generic `detail`, `WWW-Authenticate: Bearer` on 401, `Retry-After` on 429, `application/scim+json`), mapping validation, not-found, uniqueness, last-admin and unexpected errors as in contracts/scim-api.md "Errors"; `detail` never carries another person's data, a stack trace or a database message
- [X] T022 [P] Implement `server/routes/scim/middlewares/scimRateLimiter.ts` on `Redis.ephemeralClient`: `failedAuthentication` (keyed by `ctx.ip`, 30 failures per 60 s, checked before any query, consumed only on failure) and `token` (keyed by token hash, 3,000 per 60 s scaled by `RATE_LIMITER_MULTIPLIER`) (R4, FR-008)
- [X] T023 [P] Implement `server/routes/scim/ScimRedactor.ts` (headers, body keys and PATCH paths matching `password` at any depth, any remaining occurrence of the presented token, non-JSON body replaced by a length marker, 256 KB cap with truncation marker, extraction of lowercased search terms) with tests in `server/routes/scim/ScimRedactor.test.ts` (R13, FR-044)
- [X] T024 Implement `server/routes/scim/middlewares/scimAuthentication.ts`: read only `Authorization: Bearer`, reject wrong shape without a query, look up by hash on current or unexpired previous token, require `enabled`, team neither deleted nor suspended and `DirectorySyncHelper.isAvailable`, build the `DirectoryScope` and directory actor context, and on every failure consume the per-address limiter and throw the identical 401 (R3, FR-003) (depends on T014, T016, T017, T021, T022)
- [X] T025 Implement `server/routes/scim/middlewares/scimSyncLog.ts`: start a timer, and from a `finish` listener (not awaited, not queued) insert one row per data-model.md `DirectorySyncLog.requestHeaders`, `DirectorySyncLog.requestBody`, `DirectorySyncLog.responseBody`, `DirectorySyncLog.query` and `DirectorySyncLog.searchTerms` after `ScimRedactor`, set `DirectorySyncLog.resourceType` from the route, update data-model.md `DirectoryConnection.lastRequestAt` at most once a minute, write the one `Logger.info("scim", …)` line with method, route template, status, duration and workspace id only, and log and count a failed insert (R13, R20, FR-043, FR-052) (depends on T023)
- [X] T026 Create the Koa app in `server/routes/scim/index.ts` with the middleware order of plan.md "SCIM request pipeline" (context and tracer, error handler, failed-authentication limiter, authentication, sync log, token limiter, JSON body parser limited to 2 MB, router), 404 for unknown paths and 501 for `/Bulk`, `/Me` and `/.search`; mount it at `/scim/v2` in `server/services/web.ts` before CSRF middleware and only when `DIRECTORY_SYNC_ENABLED` is not false; make `defaultRateLimiter` in `server/middlewares/rateLimiter.ts` skip the mount (R1, R4)
- [X] T027 Write `server/routes/scim/authentication.test.ts`: identical 401 body and headers for missing, malformed, unknown, expired previous, revoked, disabled, unavailable and suspended-workspace cases; token in query string or body ignored; body not parsed before authentication; per-address 429 after 30 failures while a valid token from the same address still succeeds; per-token 429 with `Retry-After`; an authenticated request produces one sync log row with `authorization` stored as `[REDACTED]` and no token anywhere in the row; a failed-authentication request produces none; with `DIRECTORY_SYNC_ENABLED=false` the path returns the installation's normal 404

**Checkpoint**: Foundation ready. A request with a factory-built token reaches an empty router, is logged and redacted; every other request gets the uniform 401.

---

## Phase 3: User Story 2 - Connecting a directory (Priority: P1)

**Goal**: An admin turns Directory Sync on, picks the IdP, generates a token shown once, and the IdP's connection test passes and appears in the sync log.

**Independent Test**: quickstart.md scenario 1. Turn the feature on, generate a token, call `GET /scim/v2/ServiceProviderConfig` with it, see the request in the sync log with the credential redacted; confirm the identical 401 without a token, with a changed character and after turning the feature off.

### Tests for User Story 2

- [X] T028 [P] [US2] Write `server/routes/api/directorySync/directorySync.test.ts` for the connection endpoints: `info`, `enable` (admin only, no token yet), `rotate_token` (value returned once, hash never returned, previous token valid one hour, `revokePrevious` cuts it off, third rotation leaves at most two valid, rate limited), `update` (`provider`, `defaultRole` limited to data-model.md `DirectoryConnection.defaultRole`, Guest needing the Guests entitlement), `disable` (all four token columns null, markers cleared, welcome links deleted, `scimExternalId` kept, re-enable needs a new token), API key and OAuth token refused on every endpoint, standard authorization error when unavailable, and an audit event with the acting person for each write
- [X] T029 [P] [US2] Write `server/routes/scim/discovery.test.ts` for `/ServiceProviderConfig`, `/ResourceTypes`, `/ResourceTypes/User`, `/ResourceTypes/Group`, `/Schemas` and `/Schemas/{urn}` against contracts/scim-api.md "Endpoints", including the 401 for discovery without a token

### Implementation for User Story 2

- [X] T030 [P] [US2] Create `server/presenters/directoryConnection.ts` with the shape in contracts/management-api.md "Connection" (`baseUrl`, `token.last4`, `token.createdAt`, `token.createdBy`, `previousToken.expiresAt`, `defaultRole`, `adminAssignment`, `overview` with people count, group count, last request and failed requests in 24 hours, FR-014); it never reads data-model.md `DirectoryConnection.tokenHash` or `DirectoryConnection.previousTokenHash`
- [X] T031 [P] [US2] Create `server/presenters/directorySyncLog.ts` with the entry shape in contracts/management-api.md "Sync log"
- [X] T032 [P] [US2] Create zod schemas for `info`, `enable`, `disable`, `update`, `rotate_token` and `logs.list` (pagination only at this stage) in `server/routes/api/directorySync/schema.ts`, validating `provider` against data-model.md `DirectoryConnection.provider` and `defaultRole` against data-model.md `DirectoryConnection.defaultRole`
- [X] T033 [US2] Implement `directorySync.info`, `directorySync.enable`, `directorySync.update` and `directorySync.rotate_token` in `server/routes/api/directorySync/directorySync.ts` with `AuthenticationType.APP` only, the policies from T020, `rateLimiter` of 10 per hour on rotation, rotation as R3 (sets data-model.md `DirectoryConnection.tokenLast4`, `DirectoryConnection.tokenCreatedById`, `DirectoryConnection.tokenCreatedAt`, `DirectoryConnection.previousTokenExpiresAt` and resets `DirectoryConnection.tokenOwnerAlertSentAt`), and audit events; export the router from `server/routes/api/directorySync/index.ts` and register it in `server/routes/api/index.ts`
- [X] T034 [US2] Implement `directorySync.disable` in `server/routes/api/directorySync/directorySync.ts` in one transaction following the "Turning off" rule in data-model.md `directory_connections` (clears data-model.md `User.directoryConnectionId` and `Group.directoryConnectionId` for rows pointing at the connection, deletes the workspace's `directory_welcome_links`, keeps `User.scimExternalId`, groups, mappings and links) (FR-012)
- [X] T035 [US2] Implement `directorySync.logs.list` in `server/routes/api/directorySync/directorySync.ts`: paginated, newest first, always scoped to the session's workspace and to the last 30 days (FR-045, FR-047)
- [X] T036 [P] [US2] Implement the discovery documents in `server/routes/scim/discovery.ts` (provider configuration with `patch` and `filter` supported, `maxResults` 200, bulk, sort, ETag and change-password unsupported, scheme `oauthbearertoken`; resource types; core User, core Group and Outline User extension schemas) and register them in `server/routes/scim/index.ts` (R5, FR-001)
- [X] T037 [P] [US2] Add `directorySync: { available, enabled, provider }` to `server/presenters/team.ts` and the `manageDirectorySync` policy to the team's policies, absent when the operator has hidden the feature; mirror the fields in `app/models/Team.ts`; extend `server/presenters/team.test.ts`
- [X] T038 [P] [US2] Create `app/models/DirectoryConnection.ts` and `app/models/DirectorySyncLog.ts`, and stores `app/stores/DirectorySyncStore.ts` (info, enable, disable, update, rotate token; fetch deduplicated with `CoalescedFetch`) and `app/stores/DirectorySyncLogsStore.ts`; register both in `app/stores/RootStore.ts`
- [X] T039 [P] [US2] Create `app/scenes/Settings/components/DirectoryConnectionForm.tsx`: on/off control (admins only), IdP choice that sets the help text and label (FR-013), base URL with copy control, token line showing last four characters, who generated it and when (FR-050), previous-token expiry, and a generate or rotate action with a “Revoke the previous token immediately” option
- [X] T040 [P] [US2] Create `app/scenes/Settings/components/DirectoryTokenDialog.tsx` showing the new token and the base URL once, each with a copy control, and stating that the token cannot be shown again (FR-010); the value is held only in component state
- [X] T041 [P] [US2] Create `app/scenes/Settings/components/DirectoryOverview.tsx` with the four figures of FR-014
- [X] T042 [P] [US2] Create `app/scenes/Settings/components/DirectorySyncLogTable.tsx` as a paginated list with time, method, path, status and duration
- [X] T043 [US2] Create the scene `app/scenes/Settings/DirectorySync.tsx` composing T039 to T042, and add the lazily loaded “Directory sync” entry to `app/hooks/useSettingsConfig.ts`, visible only when the team policy `manageDirectorySync` allows and the feature is available (FR-015)

**Checkpoint**: A directory can be connected and its connection test passes; nothing can be provisioned yet.

---

## Phase 4: User Story 3 - Joiners are ready on day one (Priority: P1)

**Goal**: The IdP creates or links a person; the account has the default role, is marked directory-managed, and the person receives a welcome email whose **Get started** link gets them in.

**Independent Test**: quickstart.md scenario 2. `POST /scim/v2/Users` for a new address and for an existing one; one account per address, welcome email sent once, password nowhere in the database or logs, welcome link signs in once where email sign-in is allowed.

### Tests for User Story 3

- [X] T044 [P] [US3] Write `server/routes/scim/ScimFilter.test.ts`: the five supported attributes, `emails[type eq "work"].value` and `emails.value`, case-insensitive attribute and operator, and `invalidFilter` for every other operator, attribute, conjunction or malformed input (FR-002)
- [X] T045 [P] [US3] Write `server/routes/scim/ScimPatch.test.ts` for user paths: operation names in any case, no `path` with an object value including extension URNs and dotted names, `"True"`/`"False"` strings, `invalidPath` for unknown paths and `noTarget` for `remove` without a path (R5, FR-005)
- [X] T046 [P] [US3] Write `server/commands/directoryUserProvisioner.test.ts`: create, link ignoring case, soft-deleted account not matched, link of an admin-suspended account stays suspended, `externalId` conflict, idempotent repeat, no second welcome for an active linked account, welcome for a linked account that never signed in, two concurrent creates for one new address yield one account, and an invite racing a create yields one account (R8, FR-016 to FR-018)
- [X] T047 [P] [US3] Write `server/routes/scim/users.test.ts` for create, read, list, replace and partial update: 201 with `Location`, `userName` different from the primary email is 400 `invalidValue`, email without `type` or `primary`, list paging (`startIndex`, `count` default 100 and maximum 200), `attributes` and `excludedAttributes`, each supported filter, `password` on POST and PUT accepted and absent from the response, the `users` row, the sync log row and captured log output (FR-006), PUT omitting `active` leaves state unchanged, and a failing operation leaves nothing changed (FR-007)
- [X] T048 [P] [US3] Write `server/routes/scim/isolation.test.ts` with two workspaces that list the same allowed domain and share one person: read by id, each filter, list, PUT, PATCH and DELETE with workspace A's token never return, change or reveal workspace B's people; the 404 body for B's id is byte-identical to the one for a random id; error text contains no data from B (FR-040, SC-007)
- [X] T049 [P] [US3] Write `server/routes/auth/directoryWelcome.test.ts` for every row of contracts/management-api.md "Sign-in route": unknown and expired tokens, suspended account, changed email, Directory Sync off, first use with and without email sign-in, account with an SSO authentication, second use, two concurrent first uses (only one signs in), the `follow=true` step and the rate limit (R9, FR-033, FR-034)

### Implementation for User Story 3

- [X] T050 [P] [US3] Implement `server/routes/scim/ScimFilter.ts` (single `eq` comparison parser returning attribute and value, `invalidFilter` otherwise) (R5)
- [X] T051 [P] [US3] Implement `server/routes/scim/ScimPatch.ts` (normalizes operations to a flat list of path, operation and value for users; group paths are added in US5) (R5)
- [X] T052 [P] [US3] Implement `server/routes/scim/ScimAttributes.ts` (projection for `attributes` and `excludedAttributes`, list response envelope with `totalResults`, `startIndex`, `itemsPerPage`)
- [X] T053 [US3] Add user request schemas and IdP shape normalization to `server/routes/scim/schema.ts`: POST and PUT bodies, PATCH envelope, list query; primary email selection; `userName` equal to the primary email after trim and lowercase (FR-017); name from `name.formatted`, else given plus family, else `displayName`; `externalId` limited per data-model.md `User.scimExternalId`; `password` removed from the parsed value before any handler runs (FR-006)
- [X] T054 [P] [US3] Create `server/presenters/scimUser.ts` producing the User resource of contracts/scim-api.md (`id`, `externalId` from data-model.md `User.scimExternalId`, `userName`, `name`, `displayName`, `emails`, `active` from the real suspension state, extension `role`, `meta` with `location`); `title`, `photos` and `groups` are added by US8 and US5
- [X] T055 [US3] Implement `server/commands/directoryUserProvisioner.ts` create-or-link: under the `users:<teamId>` advisory lock look up by `lower(email)` in the workspace, link or create with the connection's data-model.md `DirectoryConnection.defaultRole`, set data-model.md `User.scimExternalId` and `User.directoryConnectionId`, refuse an identifier attached to another account with 409 `uniqueness` naming only the attribute, skip `inviteRequired` and allowed-domain checks, emit events with the directory actor, and decide whether a welcome is due (created; linked and never signed in and not already linked) (R8, FR-016, FR-018, FR-032)
- [X] T056 [US3] Make `server/commands/userInviter.ts` and `server/commands/userProvisioner.ts` take the same `users:<teamId>` advisory lock before their existence check so that an invite or SSO sign-up cannot race a directory create into a duplicate (R8 "Residual risk")
- [X] T057 [US3] Add update of name and `externalId` to `server/commands/directoryUserProvisioner.ts` for PUT and PATCH, marking the account managed (data-model.md `User.directoryConnectionId`) on any directory update and treating a PUT without `active` as no change to state (R5, R17)
- [X] T058 [US3] Implement `GET /Users`, `GET /Users/{id}`, `POST /Users`, `PUT /Users/{id}` and `PATCH /Users/{id}` in `server/routes/scim/users.ts`, each write in one transaction with the directory actor context, people loaded only through `DirectoryScope`, reads by id always from the database, lists from indexed queries with no response cache (R14, FR-009), and register the router in `server/routes/scim/index.ts` (depends on T050 to T055, T057)
- [X] T059 [P] [US3] Create `server/emails/templates/DirectoryWelcomeEmail.tsx` with a **Get started** button carrying the welcome link, sent from the workspace's usual sender; `beforeSend` reloads the recipient and returns false when missing or suspended (FR-032)
- [X] T060 [US3] Issue welcome links from `server/commands/directoryUserProvisioner.ts`: random 32-byte token stored only as data-model.md `DirectoryWelcomeLink.tokenHash` with `DirectoryWelcomeLink.email` and `DirectoryWelcomeLink.expiresAt`, and schedule `DirectoryWelcomeEmail` from `afterCommit` with non-fatal scheduling (R9)
- [X] T061 [US3] Implement `GET|POST /auth/directory.welcome` in a new `server/routes/auth/directoryWelcome.ts` registered in `server/routes/auth/index.ts`: rate limited to 5 per minute, the `follow=true` client-side POST used by `plugins/email/server/auth/email.ts`, direct sign-in through the existing `signIn(ctx, "email", …)` only when every condition in R9 holds with data-model.md `DirectoryWelcomeLink.consumedAt` claimed atomically, otherwise redirect to the workspace sign-in page with the email prefilled, or with nothing prefilled for an unknown or expired token
- [X] T062 [P] [US3] Accept a prefilled email on the sign-in page in `app/scenes/Login/Login.tsx` (read once from the query string, never used to sign in)
- [X] T063 [P] [US3] Create `server/queues/tasks/CleanupDirectoryLinksTask.ts` as a daily `CronTask` deleting `directory_welcome_links` past data-model.md `DirectoryWelcomeLink.expiresAt`, with `server/queues/tasks/CleanupDirectoryLinksTask.test.ts`

**Checkpoint**: Joiners are created or linked and can get in. Deactivation is not yet handled.

---

## Phase 5: User Story 1 - Leavers lose access in one step (Priority: P1) 🎯 MVP

**Goal**: A deactivation or delete from the IdP suspends the account, ends sessions and live editing, and makes the person's API keys and connected-app authorizations unusable in the same transaction; admins are told what stopped.

**Independent Test**: quickstart.md scenario 3. Provision a person, sign in, create an API key, send `active: false`; browser session, editing connection and API key are refused within 60 seconds and **Settings → Members** shows “Suspended by <IdP>”.

### Tests for User Story 1

- [X] T064 [P] [US1] Write `server/commands/directoryUserSuspender.test.ts`: sets suspension with data-model.md `User.suspensionSource` = directory and no suspending person, rotates `jwtSecret`, records one handover item per API key and per OAuth authentication with name, kind and last use and no secret or hash, soft-deletes the keys and destroys the authorizations, deletes unredeemed welcome links, is idempotent, emits `users.suspend` with the directory actor, and is refused when it would leave no active admin; reload models to verify persistence
- [X] T065 [P] [US1] Write `server/commands/directoryUserActivator.test.ts` for every transition in data-model.md `users` "State transitions": directory suspension lifted with a welcome sent; admin suspension and historical null source left suspended; admin suspend after directory suspend becomes sticky; revoked keys and old sessions stay invalid after reactivation
- [X] T066 [P] [US1] Extend `server/routes/scim/users.test.ts` with deactivation shapes: PATCH `active` as boolean and as `"False"`, `Replace` in any case, no-path object value, PUT with `active: false`, `DELETE` returning 204 with the account and its documents still present (FR-004), response showing `active: false`, `active: true` on an admin-suspended account returning success with `active: false`, last-admin refusal as 400 recorded in the sync log
- [X] T067 [P] [US1] Add access-path tests proving a person suspended by the directory is refused: session cookie and API key in `server/middlewares/authentication.test.ts`, OAuth access token and refresh-token grant in `server/routes/oauth/oauth.test.ts`, passkey sign-in in `plugins/passkeys/server/auth/passkeys.test.ts`, email sign-in in `plugins/email/server/auth/email.test.ts`, and SSO sign-in in `server/commands/accountProvisioner.test.ts` (R6 "To verify during implementation")
- [X] T068 [P] [US1] Extend `server/routes/api/directorySync/directorySync.test.ts` for `handover.list` and `handover.dismiss` (admin only, directory manager refused, 14-day window, dismissed items dropped, workspace scoping) and write `server/queues/tasks/DirectoryHandoverDigestTask.test.ts` (one email per workspace per day to active admins, nothing when no undismissed items, rows older than 14 days deleted)

### Implementation for User Story 1

- [X] T069 [US1] Create migration `create-directory-handover-items` and model `server/models/DirectoryHandoverItem.ts` per data-model.md `DirectoryHandoverItem.id`, `DirectoryHandoverItem.teamId`, `DirectoryHandoverItem.userId`, `DirectoryHandoverItem.kind`, `DirectoryHandoverItem.name`, `DirectoryHandoverItem.lastActiveAt`, `DirectoryHandoverItem.deactivatedAt`, `DirectoryHandoverItem.lastNotifiedAt`, `DirectoryHandoverItem.dismissedAt`, `DirectoryHandoverItem.dismissedById` and `DirectoryHandoverItem.createdAt` with its index; register in `server/models/index.ts` and add `buildDirectoryHandoverItem` to `server/test/factories.ts`
- [X] T070 [US1] Implement `server/commands/directoryUserSuspender.ts` with the four steps of R6 inside the caller's transaction and the row locked `NO_KEY_UPDATE`: suspend through `updateWithCtx(…, { name: "suspend" })` so the last-admin hook and the existing `users.suspend` processors run; rotate `jwtSecret`; write handover items then revoke API keys and OAuth authorizations; delete welcome links (FR-021, FR-036)
- [X] T071 [US1] Implement `server/commands/directoryUserActivator.ts`: unsuspend only when data-model.md `User.suspensionSource` is directory, clear the source, issue a welcome link and schedule `DirectoryWelcomeEmail` from `afterCommit`; otherwise change nothing (R7, FR-021, FR-032)
- [X] T072 [US1] Record and clear data-model.md `User.suspensionSource` in the existing `users.suspend` and `users.activate` handlers in `server/routes/api/users/users.ts` (admin suspend sets admin even over a directory suspension; activate clears it), with tests in `server/routes/api/users/users.test.ts` (R7)
- [X] T073 [US1] Wire `active` into `PUT` and `PATCH /Users/{id}` and add `DELETE /Users/{id}` (204, same effect as `active: false`) in `server/routes/scim/users.ts` and `server/routes/scim/schema.ts`, calling the commands from T070 and T071 in the request transaction and translating the last-admin model error to 400 `invalidValue` (FR-004, FR-026)
- [X] T074 [US1] Fix any access path that T067 shows does not refuse a suspended person, in `server/routes/oauth/index.ts` (refresh-token grant) and `plugins/passkeys/server/auth/passkeys.ts` (R6, plan.md "Risks")
- [X] T075 [US1] Make `server/queues/processors/UserSuspendedProcessor.ts` tolerate authorizations already destroyed by T070, and record the deactivation duration metrics of R20 (request receipt to commit in `server/commands/directoryUserSuspender.ts`, event creation to socket disconnection in `server/queues/processors/WebsocketsProcessor.ts`) through `server/logging/Metrics.ts`
- [X] T076 [P] [US1] Create `server/presenters/directoryHandoverItem.ts` and implement `directorySync.handover.list` and `directorySync.handover.dismiss` (admin only) in `server/routes/api/directorySync/directorySync.ts` and `server/routes/api/directorySync/schema.ts`, setting data-model.md `DirectoryHandoverItem.dismissedAt` and `DirectoryHandoverItem.dismissedById`
- [X] T077 [P] [US1] Create `server/emails/templates/DirectoryHandoverEmail.tsx` (owner name, item name and kind, last use, links to API keys and Applications settings, never a secret; `beforeSend` reloads the recipient and returns false when missing, suspended or no longer an admin)
- [X] T078 [US1] Create `server/queues/tasks/DirectoryHandoverDigestTask.ts` as a daily `CronTask`: per workspace, email active admins the undismissed items younger than 14 days using data-model.md `DirectoryHandoverItem.deactivatedAt` and `DirectoryHandoverItem.lastNotifiedAt` for de-duplication, then delete rows older than 14 days (R18, FR-037)
- [X] T079 [P] [US1] Expose `suspendedByDirectory` and `suspendedAt` under `includeDetails` in `server/presenters/user.ts` (extend `server/presenters/user.test.ts`), add them to `app/models/User.ts`, and show “Suspended by <IdP>” with the time in `app/scenes/Settings/components/UsersTable.tsx` using the provider label from the team's `directorySync` field
- [X] T080 [P] [US1] Create `app/scenes/Settings/components/DirectoryHandoverList.tsx` (admins only, dismiss action) and add it to `app/scenes/Settings/DirectorySync.tsx` with the supporting methods in `app/stores/DirectorySyncStore.ts`

**Checkpoint**: The P1 lifecycle (connect, join, leave) works end to end. This is the MVP.

---

## Phase 6: User Story 4 - Roles come from the directory (Priority: P2)

**Goal**: Role is resolved from the explicit role, else the highest mapped group role, else the default role; it is read-only in Outline; the directory can make someone an Admin only when an admin has opted in.

**Independent Test**: quickstart.md scenario 4, steps 4 and 5. Map a pushed group to Viewer and confirm members change within one minute; with Admin assignment off, Admin is not offered and an explicit `admin` is 400.

### Tests for User Story 4

- [X] T081 [P] [US4] Write `server/utils/DirectoryRoleResolver.test.ts`: precedence explicit, mapped (highest wins), default; Admin assignment off (resolved Admin never applied, current Admin skipped entirely, a mapping saved while on does not promote after turning off); Admin assignment on (promotion and demotion follow membership); Guest rules (entitlement and allowed domain; explicit Guest refused, mapped or default Guest falls back to Viewer) (R11, FR-023 to FR-026)
- [X] T082 [P] [US4] Extend `server/routes/api/directorySync/directorySync.test.ts` for `mappings.list`, `mappings.create`, `mappings.update`, `mappings.delete`, `groups.list` and `admin_assignment_preview`: `admin` is a validation error while the preference is off, `guest` needs the entitlement, one mapping per pushed group, mappings of another workspace are not found, each write schedules re-evaluation and records an audit event with the person
- [X] T083 [P] [US4] Write `server/queues/tasks/DirectoryRolesReevaluateTask.test.ts`: only differing rows are updated, each in its own transaction with hooks, a last-admin conflict is skipped with an audit event, unmanaged accounts are untouched, guest transitions remove and restore group memberships
- [X] T084 [P] [US4] Extend `server/policies/user.test.ts` and `server/routes/api/users/users.test.ts`: `updateRole` denied for a directory-managed account and `users.update_role` refused, except for an Admin while the preference is off; allowed again after Directory Sync is turned off
- [X] T085 [P] [US4] Extend `server/routes/scim/users.test.ts` for the extension role: each valid value on POST, PUT and PATCH (URN path and no-path object), anything else 400 `invalidValue`, `admin` refused with 400 while the preference is off, absent or null on PUT clears the explicit role, a demotion that would leave no active admin is 400

### Implementation for User Story 4

- [X] T086 [US4] Create migration `create-directory-role-mappings` and model `server/models/DirectoryRoleMapping.ts` per data-model.md `DirectoryRoleMapping.id`, `DirectoryRoleMapping.directoryConnectionId`, `DirectoryRoleMapping.directoryGroupId`, `DirectoryRoleMapping.role`, `DirectoryRoleMapping.createdById`, `DirectoryRoleMapping.createdAt` and `DirectoryRoleMapping.updatedAt`; register in `server/models/index.ts` and add `buildDirectoryRoleMapping` to `server/test/factories.ts`
- [X] T087 [US4] Implement `server/utils/DirectoryRoleResolver.ts` as a pure `resolve` function over data-model.md `User.directoryRole`, the mapped roles of the person's `directory_group_members`, data-model.md `DirectoryConnection.defaultRole`, the workspace's `TeamPreference.DirectoryAdminAssignment`, the Guests entitlement and allowed domains, returning the role to apply or "skip" (R11 points 1 to 3; the Viewer fallback is the "Needs confirmation" item and lives only here)
- [X] T088 [US4] Extract the body of `users.update_role` into `server/commands/userRoleChanger.ts` (role change, guest group clean-up, events) and call it from `server/routes/api/users/users.ts`; behavior of the existing route is unchanged and covered by its existing tests (R11)
- [X] T089 [US4] Apply roles from the directory: accept the extension role in `server/routes/scim/schema.ts` (values of data-model.md `DirectoryRoleMapping.role`, else 400 `invalidValue`), store it in data-model.md `User.directoryRole`, refuse explicit `admin` with 400 while the preference is off, and have `server/commands/directoryUserProvisioner.ts` resolve with `DirectoryRoleResolver` and apply through `userRoleChanger` on create, link, PUT and PATCH in the request transaction; return the role in `server/presenters/scimUser.ts`
- [X] T090 [US4] Implement `directorySync.mappings.list`, `.create`, `.update`, `.delete`, `directorySync.groups.list` and `directorySync.admin_assignment_preview` (admin only, returns `affectedAdminCount`) in `server/routes/api/directorySync/directorySync.ts` and `server/routes/api/directorySync/schema.ts`, with mapping-target and default-role validation against the preference and the Guests entitlement, each mapping loaded by `id` within the caller's workspace, and audit events (FR-024, FR-025, FR-027)
- [X] T091 [US4] Create `server/queues/tasks/DirectoryRolesReevaluateTask.ts`: one set-based query computes the resolved role of every managed person, differing rows are updated one by one in their own transaction through `userRoleChanger`, a last-admin refusal is recorded as an audit event and skipped (R11, SC-011)
- [X] T092 [US4] Schedule `DirectoryRolesReevaluateTask` from `afterCommit` with non-fatal scheduling after every mapping write and default-role change in `server/routes/api/directorySync/directorySync.ts`, and after a change of `TeamPreference.DirectoryAdminAssignment` in `server/routes/api/teams/teams.ts`, where the change is also recorded as an audit event with the acting admin (FR-027, FR-051); extend `server/routes/api/teams/teams.test.ts`
- [X] T093 [US4] Add the `updateRole` ability to `server/policies/user.ts` (denied when data-model.md `User.directoryConnectionId` is set, except for an Admin while the preference is off), enforce it in `users.update_role` in `server/routes/api/users/users.ts`, and expose `isDirectoryManaged` under `includeDetails` in `server/presenters/user.ts` and in `app/models/User.ts` (R17, FR-028)
- [X] T094 [P] [US4] Create `app/models/DirectoryRoleMapping.ts` and add mapping, pushed-group list, default-role and preview methods to `app/stores/DirectorySyncStore.ts`
- [X] T095 [P] [US4] Create `app/scenes/Settings/components/DirectoryRoleMappings.tsx` (default role select limited to Member, Viewer and Guest; mapping rows pairing a pushed group with a role; Admin offered only while the preference is on; Guest only with the entitlement) and add it to `app/scenes/Settings/DirectorySync.tsx`
- [X] T096 [P] [US4] Create `app/scenes/Settings/components/DirectoryAdminAssignmentDialog.tsx` confirming “Allow the directory to assign the Admin role”, stating that everyone who can manage directory sync will be able to decide who is an admin and showing the affected admin count; add the admin-only control that opens it to `app/scenes/Settings/DirectorySync.tsx`, saving through the existing `teams.update`
- [X] T097 [P] [US4] Create `app/scenes/Settings/components/DirectoryManagedBadge.tsx` (“Managed by <IdP>” from the provider label) and make the role control read-only with it for directory-managed people in `app/scenes/Settings/components/UsersTable.tsx`, `app/hooks/useUserMenuActions.tsx` and `app/actions/definitions/users.tsx`, driven by the `updateRole` policy

**Checkpoint**: Roles follow the directory for explicit and default roles; group-mapped roles work for seeded pushed groups and become reachable from the IdP once US5 lands.

---

## Phase 7: User Story 5 - Groups pushed from the directory (Priority: P2)

**Goal**: Groups pushed by the IdP become Outline groups, kept current, locked against edits in Outline, and never mixed with hand-made groups.

**Independent Test**: quickstart.md scenario 4, steps 1 to 3 and 6. Push a group with members, then add, remove and rename; the Outline group matches after each response; a hand-made group with the same name is untouched and invisible to SCIM.

### Tests for User Story 5

- [X] T098 [P] [US5] Write `server/commands/directoryGroupSyncer.test.ts`: create always makes a new group with data-model.md `Group.externalId` set; a hand-made group with the same name keeps its members and collection access; duplicate pushed name is refused; membership add, remove and replace create and destroy `GroupUser` rows one by one with per-item events; Guest members are recorded in `directory_group_members` but not in `group_users`; a role change across the Guest line adds or removes the `group_users` row; delete removes the group and the access it granted; reload models to verify persistence
- [X] T099 [P] [US5] Write `server/routes/scim/groups.test.ts`: full CRUD, list and filters, 409 `uniqueness`, name over the limit 400 `invalidValue` with nothing shortened, unknown member refuses the whole request and names the value, 1,000 `add` operations with one unknown id change nothing, more than 1,000 values is 413 `tooMany`, `remove` in each of the three accepted forms, the id of a hand-made group or another connection's group is 404 for every method, and `GET /Groups` never lists hand-made groups
- [X] T100 [P] [US5] Extend `server/policies/group.test.ts` and `server/routes/api/groups/groups.test.ts`: `groups.update`, `groups.delete`, `groups.deleteAll`, `groups.add_user`, `groups.remove_user` and `groups.update_user` refuse a pushed group while sync is on and allow it again after `directorySync.disable`; extend `server/commands/groupsSyncer.test.ts` to show sign-in group sync never touches a pushed group

### Implementation for User Story 5

- [X] T101 [P] [US5] Create `server/presenters/scimGroup.ts` (Group resource of contracts/scim-api.md; `members` from `directory_group_members`) and add the read-only `groups` attribute to `server/presenters/scimUser.ts`, present only for accounts in the connected workspace
- [X] T102 [US5] Add group request schemas to `server/routes/scim/schema.ts` (display name and identifier limits per data-model.md `DirectoryGroup.displayName` and `DirectoryGroup.externalId`) and group paths to `server/routes/scim/ScimPatch.ts` (`displayName`, `externalId`, `members` with `add`, `replace`, and `remove` by value array, by `members[value eq "<id>"]` path, or with no value), with the 1,000-value limit; extend `server/routes/scim/ScimPatch.test.ts`
- [X] T103 [US5] Implement `server/commands/directoryGroupSyncer.ts`: create (new `Group` with data-model.md `Group.directoryConnectionId` and `Group.externalId`, new `DirectoryGroup`), rename, replace and patch members, and delete, all inside the caller's transaction with rows locked `NO_KEY_UPDATE`; members must satisfy data-model.md `DirectoryGroupMember.userId` and an unknown value refuses the whole request; `group_users` rows follow the rule under data-model.md `directory_group_members` and are created and destroyed one by one with the request context (R10, FR-029, FR-030)
- [X] T104 [US5] Implement `GET /Groups`, `POST /Groups`, `GET`, `PUT`, `PATCH` and `DELETE /Groups/{id}` in `server/routes/scim/groups.ts`, groups loaded only through `DirectoryScope`, each write in one transaction, and register the router in `server/routes/scim/index.ts`
- [X] T105 [US5] Re-resolve roles when membership changes: after a membership write, `server/commands/directoryGroupSyncer.ts` resolves the affected members with `DirectoryRoleResolver` and applies differences through `userRoleChanger` in the same transaction; `server/commands/userRoleChanger.ts` materializes or removes `group_users` rows for pushed groups when a managed person's role crosses the Guest line (R10, R11)
- [X] T106 [US5] Deny `update` and `delete` on pushed groups in `server/policies/group.ts` using data-model.md `Group.directoryConnectionId`, make sure every group route listed in contracts/management-api.md "Changes to existing endpoints" authorizes through those abilities in `server/routes/api/groups/groups.ts`, and add `isDirectoryManaged` to `server/presenters/group.ts`
- [X] T107 [P] [US5] Add `isDirectoryManaged` to `app/models/Group.ts` and make rename, delete and member editing unavailable for pushed groups, with the `DirectoryManagedBadge`, in `app/scenes/Settings/components/GroupsTable.tsx`, `app/scenes/Settings/components/GroupMembersTable.tsx`, `app/scenes/Settings/components/GroupDialogs.tsx`, `app/scenes/Settings/Groups.tsx` and `app/scenes/Settings/GroupMembers.tsx`
- [X] T108 [US5] Measure a 1,000-member PATCH against a local database and record the duration in the test output of `server/routes/scim/groups.test.ts`; if it exceeds 30 seconds, batch the membership rows while keeping per-item events (plan.md "Risks")

**Checkpoint**: Pushed groups work and drive role mappings from the IdP.

---

## Phase 8: User Story 6 - Helpdesk runs it without being admins (Priority: P2)

**Goal**: An admin lets a Member manage directory sync; that person can use the Directory sync settings and nothing else an admin can.

**Independent Test**: quickstart.md scenario 5. Grant the permission; the member reaches every Directory sync action allowed by FR-049 and is refused on turn on or off, Admin assignment, links, and every other admin-only screen and endpoint; an API key is refused.

### Tests for User Story 6

- [X] T109 [P] [US6] Extend `server/policies/directorySync.test.ts` and `server/routes/api/directorySync/directorySync.test.ts` with the manager matrix: allowed on `info`, `update`, `rotate_token`, mappings, pushed-group list and all log endpoints; refused on `enable`, `disable`, `admin_assignment_preview`, `add_manager`, `remove_manager`, every `links.*` and `handover.*` endpoint, and on `teams.update`; access ends on the next request after the permission is removed, the person is suspended or the role changes
- [X] T110 [P] [US6] Add an escalation test to `server/routes/api/directorySync/directorySync.test.ts` for SC-008: with Admin assignment off, a manager using any combination of token rotation, default role, mappings and SCIM requests made with the token cannot become Admin, cannot change an Admin's email or role, and cannot reach another admin-only endpoint
- [X] T111 [P] [US6] Write `server/queues/processors/DirectoryTokenOwnerProcessor.test.ts`: one email to active admins when the person who generated the current token is suspended, demoted, deleted or loses the permission; no second email for the same token; a new email after rotation by another person who then loses access

### Implementation for User Story 6

- [X] T112 [US6] Add a hook to `server/models/User.ts` clearing data-model.md `User.directoryManager` whenever the role is no longer Member or the account is suspended, so it does not return on a later promotion (R16, FR-048); tests in `server/models/User.test.ts`
- [X] T113 [US6] Implement `directorySync.add_manager` and `directorySync.remove_manager` (admin only, target an active Member of the same workspace, audit events) in `server/routes/api/directorySync/directorySync.ts` and `server/routes/api/directorySync/schema.ts`, and expose `isDirectoryManager` under `includeDetails` in `server/presenters/user.ts`
- [X] T114 [P] [US6] Create `server/emails/templates/DirectoryTokenOwnerEmail.tsx` (recommendation to rotate, link to Directory sync settings; `beforeSend` reloads the recipient and returns false when missing, suspended or no longer an admin)
- [X] T115 [US6] Create `server/queues/processors/DirectoryTokenOwnerProcessor.ts` listening for `users.suspend`, `users.demote`, `users.delete` and `directorySync.remove_manager`; when the affected person is data-model.md `DirectoryConnection.tokenCreatedById` and can no longer manage directory sync, email the active admins once per token using data-model.md `DirectoryConnection.tokenOwnerAlertSentAt` (R16, FR-050)
- [X] T116 [P] [US6] Add `isDirectoryManager` to `app/models/User.ts` and the admin-only “Allow managing directory sync” and “Disallow managing directory sync” actions for Members in `app/actions/definitions/users.tsx`, `app/hooks/useUserMenuActions.tsx` and `app/components/UserDialogs.tsx`
- [X] T117 [US6] Make the Directory sync settings entry in `app/hooks/useSettingsConfig.ts` visible to directory managers, and in `app/scenes/Settings/DirectorySync.tsx` hide the on/off control, the Admin-assignment control, workspace links and the handover list from anyone who is not an admin

**Checkpoint**: Directory sync can be run by a helpdesk member with no other admin power.

---

## Phase 9: User Story 7 - Troubleshooting with the sync log (Priority: P2)

**Goal**: Managers filter the log, open an entry to see what was sent and answered, and download the matching entries.

**Independent Test**: quickstart.md scenario 6. Send mixed requests, filter by status class, method, resource type and an email, open an entry, download; the file matches the screen; an entry aged 31 days is gone before and after the clean-up runs.

### Tests for User Story 7

- [X] T118 [P] [US7] Extend `server/routes/api/directorySync/directorySync.test.ts` for the log: each filter alone and all combined return only entries meeting every condition; `query` matches an email or IdP identifier exactly, ignoring case, in the body, the filter value or the path; `logs.info` of another workspace's entry is not found; an entry older than 30 days is neither listed, readable nor exported even before clean-up; export equals the listed entries in the same shape, is capped at 10,000, and contains no token or password; plain members are refused (FR-045 to FR-047, SC-006)
- [X] T119 [P] [US7] Write `server/queues/tasks/CleanupDirectorySyncLogsTask.test.ts` (rows older than 30 days deleted in batches, newer rows kept)

### Implementation for User Story 7

- [X] T120 [US7] Add `statusClass`, `method`, `resourceType` and `query` to `directorySync.logs.list` in `server/routes/api/directorySync/directorySync.ts` and `server/routes/api/directorySync/schema.ts`, combined with `Op.and`, with `query` matched against data-model.md `DirectorySyncLog.searchTerms` through the GIN index and `resourceType` validated against data-model.md `DirectorySyncLog.resourceType`
- [X] T121 [US7] Implement `directorySync.logs.info` and `directorySync.logs.export` (JSON attachment, same filters and presenter as the list, at most 10,000 entries) in `server/routes/api/directorySync/directorySync.ts`
- [X] T122 [P] [US7] Create `server/queues/tasks/CleanupDirectorySyncLogsTask.ts` as a daily `CronTask` deleting rows past 30 days by data-model.md `DirectorySyncLog.createdAt` in batches
- [X] T123 [P] [US7] Add filters, entry loading and download to `app/stores/DirectorySyncLogsStore.ts`
- [X] T124 [P] [US7] Create `app/scenes/Settings/components/DirectorySyncLogDetails.tsx` showing headers received, body received and body returned for one entry
- [X] T125 [US7] Add status, method, resource-type and search filters, row selection opening the details, and a **Download** action that exports exactly the filtered entries to `app/scenes/Settings/components/DirectorySyncLogTable.tsx`

**Checkpoint**: Failed syncs can be diagnosed and handed to IdP support without exposing a secret.

---

## Phase 10: User Story 8 - Profile changes follow the directory (Priority: P3)

**Goal**: Name, job title, photo and email follow the IdP, and are read-only in Outline with a “Managed by <IdP>” badge.

**Independent Test**: Change each field through `PUT` or `PATCH /scim/v2/Users/{id}`; the profile updates, the email-change messages go to the new and the old address, and the Outline controls and routes refuse edits.

### Tests for User Story 8

- [X] T126 [P] [US8] Extend `server/routes/scim/users.test.ts` and `server/commands/directoryUserProvisioner.test.ts`: title set, changed and cleared by a PUT that omits it; photo selection rule and background import; unusable photo address ignored with the request succeeding; email change applied immediately, 409 `uniqueness` with nothing changed when the address belongs to another account, 400 for an Admin while the preference is off, welcome links deleted, the two messages scheduled after commit and neither containing a token
- [X] T127 [P] [US8] Extend `server/policies/user.test.ts` and `server/routes/api/users/users.test.ts`: `updateName` and `updateEmail` denied for a managed account; `users.update` refuses `name`; both `users.updateEmail` routes refuse, including a confirmation link issued before the account became managed; SSO sign-in does not overwrite name or email of a managed account (`server/commands/userProvisioner.test.ts`); all allowed again after Directory Sync is turned off
- [X] T128 [P] [US8] Add a test to `server/queues/tasks/UploadUserAvatarTask.test.ts` that a photo address on a private or internal network, a non-image and an oversized file are not stored (FR-019)

### Implementation for User Story 8

- [X] T129 [US8] Add `title` and `photos` to `server/routes/scim/schema.ts` and `server/presenters/scimUser.ts`, and handle them in `server/commands/directoryUserProvisioner.ts`: data-model.md `User.title` set or cleared, photo chosen as contracts/scim-api.md states and imported by scheduling the existing `UploadUserAvatarTask` from `afterCommit` with non-fatal scheduling (FR-019)
- [X] T130 [P] [US8] Create `server/emails/templates/DirectoryEmailChangedEmail.tsx` (heading “Your Outline sign-in email changed”, button to the workspace sign-in page, no token; `beforeSend` reloads the recipient and returns false when missing or suspended)
- [X] T131 [US8] Implement the email change in `server/commands/directoryUserProvisioner.ts`: applied in the transaction under the `users:<teamId>` advisory lock, refused with 409 `uniqueness` when the address belongs to another account and with 400 when the account holds Admin and the preference is off, deletes the account's welcome links, and after commit sends `DirectoryEmailChangedEmail` to the new address and the existing `EmailUpdatedEmail` to the previous one (R19, FR-020, FR-026, FR-035)
- [X] T132 [US8] Add `updateName` and `updateEmail` abilities to `server/policies/user.ts` (denied when data-model.md `User.directoryConnectionId` is set) and enforce them in `users.update` and both `users.updateEmail` routes in `server/routes/api/users/users.ts`, in any user-writing tool in `server/mcp/tools/users.ts`, and where SSO sign-in copies profile fields in `server/commands/userProvisioner.ts` and `server/commands/accountProvisioner.ts` (R17, FR-022)
- [X] T133 [P] [US8] Expose `title` in `server/presenters/user.ts` and `server/mcp/tools/users.ts`, add it to `app/models/User.ts`, and show the job title on the profile in `app/components/UserHoverCard.tsx`
- [X] T134 [US8] Show the `DirectoryManagedBadge` and make name and email read-only for managed people in `app/scenes/Settings/components/UsersTable.tsx`, `app/components/UserDialogs.tsx` and `app/scenes/Settings/Profile.tsx`, driven by the `updateName` and `updateEmail` policies; the badge is shown only in member settings to admins and directory managers (spec "PRD open questions", item 2)

**Checkpoint**: The directory is the single place to change a managed person's profile.

---

## Phase 11: User Story 9 - One company, several workspaces (Priority: P3)

**Goal**: Workspaces linked with approval from an admin of each side receive lifecycle and profile changes for the same person; unlinked workspaces stay invisible.

**Independent Test**: quickstart.md scenario 7. Link A and B with approval, deactivate a person present in A, B and C through A's token; A and B are suspended, C is untouched and its id is 404; removing the link makes B's id 404 on the next request.

### Tests for User Story 9

- [X] T135 [P] [US9] Extend `server/routes/api/directorySync/directorySync.test.ts` for links: request by workspace address gives the same response whether or not it exists, at most 5 pending, rate limited, approval only by an admin of the other workspace, delete by an admin of either side, a link loaded by `id` from a third workspace is not found, managers refused on all four endpoints, endpoints unavailable on self-hosted, pending requests expire after 7 days, audit events with the acting person
- [X] T136 [P] [US9] Extend `server/routes/scim/isolation.test.ts` with workspaces A, B (approved link) and C (same allowed domain, no link), plus a pending-only link: B's id is accepted for GET, PUT, PATCH and DELETE; `userName eq` checks A then B in link-creation order; unfiltered lists return A only; C's id and the pending workspace's id are the identical 404; removing the link makes B's id 404 on the next request; `groups` and `role` are present only for A's accounts
- [X] T137 [P] [US9] Extend `server/commands/directoryUserSuspender.test.ts`, `server/commands/directoryUserActivator.test.ts` and `server/commands/directoryUserProvisioner.test.ts` for fan-out: deactivate, reactivate, name, email, title and photo apply to the same-email account in each linked workspace in one transaction; role and group changes apply in A only; creation is never fanned out; last admin, Admin email with B's own preference off, or an address already used in B skip B with an audit event in B and a note in the sync log while A's change succeeds; the same condition in A refuses the request

### Implementation for User Story 9

- [X] T138 [US9] Create migration `create-directory-workspace-links` and model `server/models/DirectoryWorkspaceLink.ts` per data-model.md `DirectoryWorkspaceLink.id`, `DirectoryWorkspaceLink.directoryConnectionId`, `DirectoryWorkspaceLink.teamId`, `DirectoryWorkspaceLink.linkedTeamId`, `DirectoryWorkspaceLink.requestedById`, `DirectoryWorkspaceLink.approvedById`, `DirectoryWorkspaceLink.approvedAt`, `DirectoryWorkspaceLink.expiresAt`, `DirectoryWorkspaceLink.createdAt` and `DirectoryWorkspaceLink.updatedAt` with its two indexes; register in `server/models/index.ts` and add `buildDirectoryWorkspaceLink` to `server/test/factories.ts`
- [X] T139 [US9] Implement `directorySync.links.list`, `.request`, `.approve` and `.delete` (cloud only, admin only, session only) in `server/routes/api/directorySync/directorySync.ts` and `server/routes/api/directorySync/schema.ts` with `server/presenters/directoryWorkspaceLink.ts`, following the state transitions under data-model.md `directory_workspace_links`; removal deletes the row and clears data-model.md `User.directoryConnectionId` in the linked workspace in the same transaction (R15, FR-039)
- [X] T140 [US9] Extend `server/utils/DirectoryScope.ts` to read, per request, the approved links of an enabled connection (data-model.md `DirectoryWorkspaceLink.approvedAt` set), accept a person id from any workspace in scope, search `userName` in the connected workspace first and then linked ones in link-creation order, and keep unfiltered lists and all group look-ups on the connected workspace (FR-042)
- [X] T141 [US9] Fan out lifecycle and profile changes in `server/commands/directoryUserSuspender.ts`, `server/commands/directoryUserActivator.ts` and `server/commands/directoryUserProvisioner.ts` to the account with the same lowercased email in every other workspace in scope, in one transaction with the per-workspace advisory locks taken in sorted order, marking those accounts managed; apply each linked workspace's own last-admin, Admin-email and uniqueness protections by skipping that workspace, recording a `directorySync.link_skip` audit event there and a note in the sync log entry (R15, FR-038, FR-041; the skip rule is the "Needs confirmation" item and lives only here)
- [X] T142 [P] [US9] Extend `server/queues/tasks/CleanupDirectoryLinksTask.ts` to delete pending requests past data-model.md `DirectoryWorkspaceLink.expiresAt`, and extend `server/queues/tasks/CleanupDirectoryLinksTask.test.ts`
- [X] T143 [P] [US9] Create `app/models/DirectoryWorkspaceLink.ts` and `app/scenes/Settings/components/DirectoryWorkspaceLinks.tsx` (cloud and admins only): request by workspace address, list with state and direction, withdraw, decline, unlink, and an approval dialog stating that the other workspace's directory will be able to suspend, reactivate, rename and change the sign-in email of people in this workspace; add it to `app/scenes/Settings/DirectorySync.tsx` with store methods in `app/stores/DirectorySyncStore.ts`

**Checkpoint**: All user stories are independently functional.

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Hardening and verification across stories (plan.md delivery step 11)

- [X] T144 [P] Add request-count (tagged by status class and provider) and request-duration metrics for the SCIM mount in `server/routes/scim/middlewares/scimSyncLog.ts` through `server/logging/Metrics.ts`, and add a test in `server/routes/scim/authentication.test.ts` that captured operational log output for a request with a password and a token contains neither, nor the query string, headers or body (R20, FR-052)
- [X] T145 [P] Add a redaction sweep test in `server/routes/scim/ScimRedactor.test.ts` driven by the real request shapes of Okta, Entra ID, JumpCloud and OneLogin listed in R5, asserting that no stored row, export or log line contains the token or a password (SC-006)
- [X] T146 Review every new exported function, class and component under `server/routes/scim/`, `server/routes/api/directorySync/`, `server/commands/`, `server/utils/`, `server/models/`, `server/presenters/`, `server/queues/` and `app/scenes/Settings/` for JSDoc, class member order, absence of `any` and type assertions, and early returns, as `AGENTS.md` requires
- [X] T147 Run `yarn format`, `yarn lint` and `yarn tsc`, then every test file listed under "Automated checks" in `specs/001-scim-directory-sync/quickstart.md`, and fix what fails
- [ ] T148 Run the manual scenarios 1 to 7 of `specs/001-scim-directory-sync/quickstart.md` against a local instance (the `verify-outline` skill can launch one) and fix what fails
- [ ] T149 Run the load scenario 9 of `specs/001-scim-directory-sync/quickstart.md` (9,000 people, 40-minute cycles, 25-per-second bursts, then sustained traffic above 50 per second) and tune the limiter in `server/routes/scim/middlewares/scimRateLimiter.ts` or the queries in `server/routes/scim/users.ts` only if a cycle is throttled or fails (SC-005)
- [ ] T150 Run the four IdP validators of scenario 8 in `specs/001-scim-directory-sync/quickstart.md` against a publicly reachable test instance and fix shape handling in `server/routes/scim/schema.ts` and `server/routes/scim/ScimPatch.ts` until each passes with no custom configuration (SC-002); this needs IdP tenant access and cannot be completed from the repository alone
- [X] T151 Run a security review of the complete diff against the table "Security properties and where they are enforced" in `specs/001-scim-directory-sync/plan.md`, confirming each property has the named enforcement point and a test

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3+)**: All depend on Foundational phase completion
- **Polish (Phase 12)**: Depends on all desired user stories being complete

### User Story Dependencies

| Story | Needs | Notes |
|---|---|---|
| US2 Connect (P1) | Phase 2 | No dependency on another story. |
| US3 Joiners (P1) | Phase 2 | Tests use a factory-built connection, so US2 is not required to test it. End-to-end use needs US2 for a token. |
| US1 Leavers (P1) | Phase 2, US3 | Extends `server/routes/scim/users.ts` and reuses `DirectoryWelcomeEmail`. |
| US4 Roles (P2) | Phase 2, US3 | Explicit and default roles need only US3. Group-mapped roles are testable with seeded `directory_groups`; reachable from an IdP after US5. |
| US5 Groups (P2) | Phase 2, US3 | Uses `DirectoryRoleResolver` and `userRoleChanger` from US4 in T105. T098 to T104, T106 and T107 can be built before US4. |
| US6 Managers (P2) | Phase 2, US2 | The full refusal matrix (T109, T110) covers endpoints from US1, US4, US7 and US9; add each row when that endpoint exists. |
| US7 Sync log (P2) | Phase 2, US2 | Extends the basic list from T035 and T042. |
| US8 Profile (P3) | Phase 2, US3 | Reuses `DirectoryManagedBadge` from US4 (T097); create it in T134 if US4 is not built. |
| US9 Links (P3) | Phase 2, US3, US1 | Fan-out of title, photo and email needs US8. |

Story completion order: **US2 → US3 → US1** (MVP), then **US4 → US5 → US6 → US7**, then **US8 → US9**.

```text
Setup → Foundational ─┬─ US2 ─┬─ US6
                      │       └─ US7
                      └─ US3 ─┬─ US1 ──────────┐
                              ├─ US4 ── US5    ├─ US9
                              └─ US8 ──────────┘
```

### Within Each User Story

- Tests are written first and fail before the implementation they cover
- Migrations and models before commands
- Commands before routes
- Server before the client code that calls it
- Story complete before moving to the next priority

### Tasks that touch a shared file

These files are edited by several stories; tasks on the same file are never parallel with each other.

- `server/routes/api/directorySync/directorySync.ts` and `schema.ts`: T033, T034, T035, T076, T090, T092, T113, T120, T121, T139
- `server/routes/api/directorySync/directorySync.test.ts`: T028, T068, T082, T109, T110, T118, T135
- `server/routes/scim/users.ts`: T058, T073; `server/routes/scim/schema.ts`: T053, T073, T089, T102, T129
- `server/routes/scim/users.test.ts`: T047, T066, T085, T126
- `server/commands/directoryUserProvisioner.ts`: T055, T057, T060, T089, T129, T131, T141
- `server/models/User.ts`: T008, T112; `server/policies/user.ts`: T093, T132; `server/presenters/user.ts`: T079, T093, T113, T133
- `server/routes/api/users/users.ts`: T072, T088, T093, T132
- `app/scenes/Settings/DirectorySync.tsx`: T043, T080, T095, T096, T117, T143; `app/scenes/Settings/components/UsersTable.tsx`: T079, T097, T134; `app/models/User.ts`: T079, T093, T116, T133

### Parallel Opportunities

- Phase 1: T001 to T005 together.
- Phase 2: after T007, the schema tasks T009 to T012 together (T008 is serial with nothing else on `User.ts`); T021, T022 and T023 together; T015 alongside T016.
- Each story: all of its test tasks together; then the tasks marked [P] in its implementation list.
- After Phase 2, US2 and US3 can be built by two people at once. After US3, US1, US4 and US8 can proceed side by side if the shared files listed above are coordinated.

---

## Parallel Example: User Story 2

```bash
# Tests for User Story 2 together:
Task: "T028 Write server/routes/api/directorySync/directorySync.test.ts for the connection endpoints"
Task: "T029 Write server/routes/scim/discovery.test.ts"

# Presenters, schemas, discovery and client pieces together:
Task: "T030 Create server/presenters/directoryConnection.ts"
Task: "T031 Create server/presenters/directorySyncLog.ts"
Task: "T032 Create zod schemas in server/routes/api/directorySync/schema.ts"
Task: "T036 Implement server/routes/scim/discovery.ts"
Task: "T038 Create client models and stores"
Task: "T039 to T042 Create the four settings components"
```

## Parallel Example: User Story 3

```bash
# Tests for User Story 3 together:
Task: "T044 ScimFilter.test.ts"   Task: "T045 ScimPatch.test.ts"
Task: "T046 directoryUserProvisioner.test.ts"   Task: "T047 users.test.ts"
Task: "T048 isolation.test.ts"   Task: "T049 directoryWelcome.test.ts"

# Protocol helpers together:
Task: "T050 ScimFilter.ts"   Task: "T051 ScimPatch.ts"   Task: "T052 ScimAttributes.ts"
Task: "T054 presenters/scimUser.ts"   Task: "T059 DirectoryWelcomeEmail.tsx"
```

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "T064 directoryUserSuspender.test.ts"   Task: "T065 directoryUserActivator.test.ts"
Task: "T066 users.test.ts deactivation shapes"   Task: "T067 access-path tests"
Task: "T068 handover endpoint and digest tests"

# After T070 to T073:
Task: "T076 handover presenter and endpoints"   Task: "T077 DirectoryHandoverEmail.tsx"
Task: "T079 Suspended by <IdP> in member settings"   Task: "T080 DirectoryHandoverList.tsx"
```

## Parallel Example: User Stories 4 to 9

```bash
# US4: T081 to T085 together; then T094 to T097 together once T090 and T093 are done
# US5: T098 to T100 together; T101 and T107 alongside T102 to T104
# US6: T109 to T111 together; T114 and T116 alongside T112 and T113
# US7: T118 and T119 together; T122, T123 and T124 together
# US8: T126 to T128 together; T130 and T133 alongside T129
# US9: T135 to T137 together; T142 and T143 after T138 and T139
```

---

## Implementation Strategy

### MVP First (the three P1 stories)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: US2, connect. **Validate** with quickstart.md scenario 1.
4. Complete Phase 4: US3, joiners. **Validate** with scenario 2.
5. Complete Phase 5: US1, leavers. **Validate** with scenario 3.
6. **STOP and VALIDATE**: the joiner and leaver lifecycle works end to end with the default role. Run T147 for the files that exist.

US2 alone can be demonstrated (a passing connection test), but the smallest release that answers the customer need in spec.md is US2 + US3 + US1.

### Incremental Delivery

1. Setup + Foundational → an authenticated, logged, rate-limited SCIM mount
2. US2 → IdP connection test passes
3. US3 → joiners provisioned and welcomed
4. US1 → leavers lose all access (MVP)
5. US4 → roles from the directory
6. US5 → pushed groups, group-mapped roles from the IdP
7. US6 → helpdesk delegation
8. US7 → sync log filters, details and download
9. US8 → profile sync and read-only fields
10. US9 → linked workspaces
11. Polish → validators, load, review

Each step leaves earlier stories working. The cloud rollout stays behind `TeamFlag.DirectorySync` until `DIRECTORY_SYNC_GENERAL_AVAILABILITY` is set (R2), so steps can ship as they finish.

### Parallel Team Strategy

1. The team completes Setup and Foundational together.
2. Developer A takes US2 then US6 and US7 (management API and settings). Developer B takes US3 then US1 (SCIM Users and lifecycle).
3. After US3: Developer C takes US4 then US5; US8 and US9 follow when US1 is done.
4. Coordinate on the shared files listed above.

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Each migration task also runs `yarn db:migrate` and checks the rollback (`down`) path
- Tests that check persistence reload the model rather than trusting in-memory state
- Commit after each task or logical group
- Stop at any checkpoint to validate the story independently
- Carried forward unconfirmed (research.md "Open items"): the spec's ten departures from the PRD, the Viewer fallback (T087) and the linked-workspace skip rule (T141). Webhook subscriptions and third-party integrations created by a deactivated person keep running; no task changes that.
