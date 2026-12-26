---
description: "Task list for Directory Sync (SCIM 2.0 provisioning)"
---

# Tasks: Directory Sync (SCIM 2.0 provisioning)

**Input**: Design documents from `/specs/001-directory-sync/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/scim-api.md](./contracts/scim-api.md), [contracts/settings-api.md](./contracts/settings-api.md), [quickstart.md](./quickstart.md)

**Tests**: Included. The spec does not ask for TDD, but `AGENTS.md`, the plan's gates and risks, and the quickstart name the tests that must exist. Tests are collocated `.test.ts` files.

**Organization**: One phase per user story, in the spec's priority order.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with its neighbors (different files) once any task it names in "depends on" is done
- **[Story]**: The user story the task serves (US1 to US8)
- `R1` to `R22` and `F1` to `F17` refer to [research.md](./research.md). `FR-` and `SC-` refer to [spec.md](./spec.md)
- Every `table.column` name listed after "Fields" is defined in [data-model.md](./data-model.md) under the heading of that table. The definition there is authoritative for type, nullability, allowed values and uniqueness

## Decisions made while generating tasks

| Decision                                                                                | Reason                                                                                                                                                                   |
| --------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| All migrations and models are in Phase 2                                                | The tables reference each other and ship as one additive migration set, so later stories do not wait on schema work                                                      |
| Welcome links (plan phase 3) are built in US2, before suspension (plan phase 2) in US3  | Follows the spec's story order and lets US3 send the reactivation email. The plan's rule still holds: **no design partner connects until US1, US2 and US3 are all done** |
| Read-only enforcement (FR-018) is in US3, although its acceptance scenario is under US4 | The plan delivers it with suspension, before design partners                                                                                                             |
| US1 includes a basic log list; filters, details and download are in US6                 | US1's independent test needs to see requests in Log                                                                                                                      |
| US1 includes user reads; writes are in US2                                              | IdP connection tests look up a user                                                                                                                                      |
| Resolving IDs and lookups is put in one file, `server/utils/scim/resolver.ts`           | The plan requires "one resolver for all lookups" but names no file                                                                                                       |
| Tests are written before the implementation tasks of the same story                     | They should fail first                                                                                                                                                   |

## Rules for every task

- Follow `AGENTS.md`: strict types, no `any`, JSDoc on exports, curly braces, `NO_KEY_UPDATE` row locks, no new Markdown files, no manual translation strings.
- Server tests that use `vi.mock` start with `// @vitest-isolate true`.
- Never put a token, code, password or SCIM body in a log line, event, queue payload, email prop or error message.
- Take locks in the order given in R4.
- Every settings route uses `auth({ type: AuthenticationType.APP })` (FR-035).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Constants and configuration that everything else imports

- [X] T001 [P] Add `PlanFeature.DirectorySync = "directorySync"` in `shared/types/plans.ts`, and check that no plan logic needs to change (R19)
- [X] T002 [P] Add `AuthenticationType.SCIM = "scim"` and a `DirectoryProvider` enum (values per data-model.md `directory_connections.provider`) in `shared/types/auth.ts`, then fix any exhaustive use of `AuthenticationType` that `yarn tsc` reports
- [X] T003 [P] Add the documented boolean `SCIM_ENABLED`, defaulting to `false` for now (see plan "Delivery Order"), in `server/env.ts` and `.env.sample`
- [X] T004 [P] Add `TeamFlag.DirectorySync` in `server/models/Team.ts` (R19)
- [X] T005 [P] Add the audit events listed in contracts/settings-api.md "Audit events", plus `groups.add_user` and `groups.remove_user`, to `AUDIT_EVENTS` in `shared/utils/EventHelper.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, attribution, locks, availability and policies

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Migrations

- [X] T006 Create the migration for `directory_connections` in `server/migrations/` with `yarn sequelize migration:create --name=create-directory-connections`, with every column, unique constraint and default per data-model.md `directory_connections`
- [X] T007 Create the migration for `directory_role_mappings`, `external_group_members`, `directory_links`, `directory_link_operations`, `directory_sync_logs`, `directory_handover_items` and `welcome_links` in `server/migrations/`, including the indexes and cascade rules in data-model.md "New tables" (depends on T006)
- [X] T008 Create the migration that changes existing tables in `server/migrations/`: add the `users` columns, change `external_groups` (nullable columns, `directoryConnectionId`, one-source check), and drop `NOT NULL` on `groups.createdById` and `group_users.createdById`. The `down` deletes the rows that would violate the restored constraints and says so in a comment (depends on T006)
- [X] T009 Create one migration per index on the existing tables `users` and `external_groups` in `server/migrations/`, each using `CREATE INDEX CONCURRENTLY` outside a transaction, per data-model.md "Changed tables" and "Migration order" (depends on T008)

### Models

- [X] T010 [P] Create `server/models/DirectoryConnection.ts` with `isOn`, base URL, token matching and an advisory lock name helper. Fields per data-model.md: `directory_connections.teamId`, `directory_connections.createdById`, `directory_connections.provider`, `directory_connections.enabledAt`, `directory_connections.defaultRole`, `directory_connections.managesAdmins`, `directory_connections.tokenHash`, `directory_connections.tokenLast4`, `directory_connections.tokenCreatedAt`, `directory_connections.tokenCreatedById`, `directory_connections.previousTokenHash`, `directory_connections.previousTokenExpiresAt`, `directory_connections.tokenReplacementRequestedAt`, `directory_connections.protectedAdminId`, `directory_connections.lastRequestAt`
- [X] T011 [P] Create `server/models/DirectoryRoleMapping.ts`, validating that the group belongs to the same connection (FR-027). Fields per data-model.md: `directory_role_mappings.directoryConnectionId`, `directory_role_mappings.externalGroupId`, `directory_role_mappings.role`
- [X] T012 [P] Create `server/models/ExternalGroupMember.ts` with a composite key. Fields per data-model.md: `external_group_members.externalGroupId`, `external_group_members.userId`
- [X] T013 [P] Create `server/models/DirectoryLink.ts` with a scope or static finder for effective links ordered by approval time. Fields per data-model.md: `directory_links.directoryConnectionId`, `directory_links.teamId`, `directory_links.linkedTeamId`, `directory_links.requestedById`, `directory_links.approvedById`, `directory_links.revokedById`, `directory_links.codeHash`, `directory_links.codeExpiresAt`, `directory_links.includeAdminEmails`, `directory_links.approvedAt`, `directory_links.revokedAt`
- [X] T014 [P] Create `server/models/DirectoryLinkOperation.ts`. Fields per data-model.md: `directory_link_operations.sequence`, `directory_link_operations.directoryLinkId`, `directory_link_operations.targetUserId`, `directory_link_operations.changes`, `directory_link_operations.status`, `directory_link_operations.reason`, `directory_link_operations.attempts`, `directory_link_operations.completedAt`
- [X] T015 [P] Create `server/models/DirectorySyncLog.ts` without `updatedAt`. Fields per data-model.md: `directory_sync_logs.teamId`, `directory_sync_logs.directoryConnectionId`, `directory_sync_logs.method`, `directory_sync_logs.path`, `directory_sync_logs.query`, `directory_sync_logs.resource`, `directory_sync_logs.status`, `directory_sync_logs.durationMs`, `directory_sync_logs.requestHeaders`, `directory_sync_logs.requestBody`, `directory_sync_logs.responseBody`, `directory_sync_logs.bodyOmittedReason`, `directory_sync_logs.searchTerms`, `directory_sync_logs.createdAt`
- [X] T016 [P] Create `server/models/DirectoryHandoverItem.ts` with an "outstanding" scope. Fields per data-model.md: `directory_handover_items.teamId`, `directory_handover_items.userId`, `directory_handover_items.type`, `directory_handover_items.credentialId`, `directory_handover_items.name`, `directory_handover_items.scope`, `directory_handover_items.lastActiveAt`, `directory_handover_items.expiresAt`, `directory_handover_items.assignedToId`, `directory_handover_items.assignedById`, `directory_handover_items.assignedAt`, `directory_handover_items.closedAt`, `directory_handover_items.lastNotifiedAt`
- [X] T017 [P] Create `server/models/WelcomeLink.ts` with a derived token, constant-time token parsing, a validity check, and static `revokeForUser` and `revokeForTeam` (R17). Fields per data-model.md: `welcome_links.userId`, `welcome_links.teamId`, `welcome_links.email`, `welcome_links.expiresAt`, `welcome_links.firstUsedAt`, `welcome_links.revokedAt`
- [X] T018 [P] Add the new columns and associations to `server/models/User.ts`. Fields per data-model.md: `users.directoryConnectionId`, `users.directoryExternalId`, `users.directoryRole`, `users.profileDirectoryConnectionId`, `users.suspendedByConnectionId`, `users.jobTitle`, `users.isDirectoryManager`, `users.email`
- [X] T019 [P] Update `server/models/ExternalGroup.ts`, `server/models/Group.ts` and `server/models/GroupUser.ts`. Make `isUniqueNameInTeam` treat a directory group's own row ID as its scope (F9, R6). Fields per data-model.md: `external_groups.authenticationProviderId`, `external_groups.directoryConnectionId`, `external_groups.externalId`, `external_groups.name`, `external_groups.groupId`, `groups.externalId`, `groups.createdById`, `group_users.createdById`
- [X] T020 Export the new models from `server/models/index.ts` and add `buildDirectoryConnection` (returning the plain token too), `buildDirectoryGroup`, `buildDirectoryLink` and `buildWelcomeLink` to `server/test/factories.ts` (depends on T010 to T019)

### Attribution, locks, availability and policies

- [X] T021 [P] Add `LockHelper.acquireShared` in `server/storage/LockHelper.ts`, with tests in `server/storage/LockHelper.test.ts` that shared holders do not block each other and do block an exclusive one (R4)
- [X] T022 Let the auth context carry `teamId` and `directoryConnectionId` without a user, in `server/types.ts` and `server/context.ts`, and use them in `insertEvent` in `server/models/base/Model.ts` and `createFromContext` in `server/models/Event.ts`: null actor, connection ID in `data`, workspace set for `groups.add_user`, and no self-attribution on create (FR-056). Fields per data-model.md: `events.authType`, `events.actorId`. Also type the new event names (F2, F3, R20) (depends on T020)
- [X] T023 Handle null actors and creators in `server/presenters/event.ts`, `server/presenters/groupUser.ts`, `server/routes/api/events/events.ts`, `server/queues/tasks/GroupUserNotificationsTask.ts`, `server/queues/processors/WebsocketsProcessor.ts` and `plugins/webhooks/server/presenters/webhook.ts`. `events.list` includes null-actor events only when `authType` is `scim`, and names the actor "Directory sync" (F4). Check every other use of `event.actorId` for `users.*` and `groups.*` events (depends on T022)
- [X] T024 [P] Accept a missing actor in `app/models/Event.ts` and in the components that show events, starting from `app/stores/EventsStore.ts`
- [X] T025 [P] Create `isDirectorySyncAvailable(team)` in `server/policies/utils.ts` (R19) and the full ability table from contracts/settings-api.md "Policies" in `server/policies/directorySync.ts`. Load it from `server/policies/index.ts`. Connection state is checked in routes, not in policies (depends on T020)
- [X] T026 [P] Test every cell of the ability table, self-hosted and cloud availability, and the flag and plan combinations in `server/policies/directorySync.test.ts` (depends on T025)
- [X] T027 [P] Ignore the new `directory*` events in `plugins/webhooks/server/tasks/DeliverWebhookTask.ts` and cover it in the collocated test
- [X] T028 [P] Delete link operations, sync logs and handover items in batches before the team in `server/commands/teamPermanentDeleter.ts`, and extend `server/commands/teamPermanentDeleter.test.ts` (depends on T020)
- [X] T029 [P] Remove a deleted person's `external_group_members` and `welcome_links` in `server/queues/processors/UserDeletedProcessor.ts` (soft deletion does not cascade), and extend `server/queues/processors/UserDeletedProcessor.test.ts` (depends on T020)
- [X] T030 Test event attribution for `users.create`, `users.update`, `groups.create` and `groups.add_user` with a SCIM context in `server/models/base/Model.test.ts`, and the audit list response in `server/routes/api/events/events.test.ts` (depends on T022, T023)

**Checkpoint**: Migrations run up and down, existing suites pass, user stories can begin

---

## Phase 3: User Story 1 - Connect a directory (Priority: P1) 🎯 MVP

**Goal**: An admin turns the feature on, generates a token, and the IdP's connection test succeeds and is visible.

**Independent Test**: Turn the feature on, generate a token, call `ServiceProviderConfig` and look up a user by `userName`. Both requests show in Overview and Log within one second. Quickstart scenario 1.

### Tests for User Story 1

- [X] T031 [P] [US1] Test filter parsing in `server/utils/scim/filter.test.ts`: all supported filters, case-insensitive attributes and operators, escaped quotes, and `invalidFilter` for everything else
- [X] T032 [P] [US1] Test redaction in `server/utils/scim/redact.test.ts`: headers, query and filter literals, nested bodies, PATCH `path` plus `value`, `{name,value}` pairs, `ol_*_` credentials anywhere, repeated secret values, and that everything else is kept (R16, FR-053)
- [X] T033 [P] [US1] Test `/scim/v2` access in `server/routes/scim/authentication.test.ts`: the identical 401 body for every failure listed in contracts/scim-api.md "Errors"; sessions, API keys, OAuth tokens, cookies and query tokens refused; a SCIM token refused on `/api`; two valid tokens for one hour; immediate revocation; 429 with `Retry-After`; the failure limit not blocking a valid token from the same address; 404 when `SCIM_ENABLED` is false
- [X] T034 [P] [US1] Test discovery documents, pagination, `attributes`, `excludedAttributes`, 404 for bad IDs, 413 while reading an oversized body, and isolation between two workspaces with identical queries in `server/routes/scim/index.test.ts`
- [X] T035 [P] [US1] Test the log writer in `server/routes/scim/middlewares/syncLog.test.ts`: an entry for success and failure, none for failed authentication, no stored body for invalid JSON or oversized bodies, and an unchanged response when the insert fails
- [X] T036 [P] [US1] Test `directorySync.*` routes in `server/routes/api/directorySync/directorySync.test.ts`: permissions, API key refusal, token shown once and never returned by `info`, state transitions in data-model.md `directory_connections`, audit events without secrets, and turning off when the workspace is no longer eligible

### SCIM service

- [X] T037 [P] [US1] Create SCIM error types and the error presenter in `server/utils/scim/errors.ts` with the statuses and `scimType` values in contracts/scim-api.md "Errors". `detail` never repeats request values
- [X] T038 [P] [US1] Implement the filter parser in `server/utils/scim/filter.ts` (R2, FR-008)
- [X] T039 [P] [US1] Implement `redactScimExchange` in `server/utils/scim/redact.ts` (R16)
- [X] T040 [P] [US1] Implement extraction of lower-cased emails, external IDs and resource IDs in `server/utils/scim/searchTerms.ts`, per data-model.md `directory_sync_logs.searchTerms`, with tests in `server/utils/scim/searchTerms.test.ts`. Credentials must never become search terms
- [X] T041 [P] [US1] Add `distribution` to `server/logging/Metrics.ts`
- [X] T042 [US1] Implement bearer authentication in `server/routes/scim/middlewares/authentication.ts`: look up by hash, then check connection, workspace and eligibility; set the SCIM auth context; limit failures to 30 per minute per IP with `Redis.ephemeralClient` (R3, FR-009, FR-011) (depends on T037)
- [X] T043 [P] [US1] Implement the 50 requests per second per token limiter with `Redis.ephemeralClient` in `server/routes/scim/middlewares/rateLimiter.ts`. It respects `RATE_LIMITER_ENABLED` (depends on T037)
- [X] T044 [P] [US1] Implement the 1 MB body reader, which counts bytes as they arrive and accepts both content types, in `server/routes/scim/middlewares/body.ts` (depends on T037)
- [X] T045 [P] [US1] Implement the error middleware, including 503 for temporary database errors, in `server/routes/scim/middlewares/errors.ts` (depends on T037)
- [X] T046 [US1] Implement the log writer in `server/routes/scim/middlewares/syncLog.ts`: insert after the response finishes, update `lastRequestAt` at most once a minute, emit the metrics and the single log line in plan "Observability", report failures without the entry, and await pending inserts through `server/utils/ShutdownHelper.ts` (R15, FR-052, FR-058) (depends on T039, T040, T041)
- [X] T047 [P] [US1] Implement ServiceProviderConfig, ResourceTypes and Schemas in `server/routes/scim/discovery.ts`
- [X] T048 [P] [US1] Create the SCIM user presenter in `server/presenters/scimUser.ts` with attribute selection, per contracts/scim-api.md "User"
- [X] T049 [US1] Create the only entry point for finding people and groups in `server/utils/scim/resolver.ts`, limited to the connected workspace. Unmanaged accounts are visible (R5); invalid IDs are "not found" (FR-010) (depends on T038)
- [X] T050 [US1] Implement `GET /Users` and `GET /Users/:id` in `server/routes/scim/users.ts`, and query validation in `server/routes/scim/schema.ts`. Page size, order and scope follow contracts/scim-api.md (depends on T048, T049)
- [X] T051 [US1] Assemble the Koa app in `server/routes/scim/index.ts` in the contract's handling order and mount it before CSRF in `server/services/web.ts` (FR-007). Make the default limiter skip `/scim` in `server/main.ts` (F1), and confirm the `http` debug logger and error reporting do not expose query values or bodies (depends on T042 to T047, T050)

### Settings API

- [X] T052 [US1] Implement enable, disable, generate token and revoke previous token as methods on `server/models/DirectoryConnection.ts`, each under the exclusive directory lock and in one transaction. Disabling clears both hashes and revokes the workspace's welcome links (FR-002, FR-004, FR-005, FR-041)
- [X] T053 [P] [US1] Create `server/presenters/directoryConnection.ts` with token metadata and never a hash, and export it from `server/presenters/index.ts`
- [X] T054 [US1] Implement `directorySync.info`, `.enable`, `.disable`, `.update` (provider only for now), `.generateToken`, `.revokePreviousToken` and `.overview` in `server/routes/api/directorySync/directorySync.ts` with `schema.ts` and `index.ts`, and register them in `server/routes/api/index.ts`. Overview returns the counts in FR-006 and the email and token warnings (depends on T052, T053)
- [X] T055 [US1] Implement `directorySyncLogs.list` with pagination, newest first and no bodies, in `server/routes/api/directorySyncLogs/directorySyncLogs.ts` with `schema.ts` and `index.ts`, plus `server/presenters/directorySyncLog.ts`, and register it in `server/routes/api/index.ts` (depends on T054)

### Settings UI

- [X] T056 [P] [US1] Create `app/models/DirectoryConnection.ts` and `app/stores/DirectoryConnectionStore.ts` using `CoalescedFetch`, and `app/models/DirectorySyncLog.ts` and `app/stores/DirectorySyncLogsStore.ts`. Register both stores in `app/stores/RootStore.ts`
- [X] T057 [US1] Add the Directory Sync switch, with a confirmation dialog for turning off, to `app/scenes/Settings/Authentication.tsx` (depends on T056)
- [X] T058 [US1] Create the tabbed page in `app/scenes/Settings/DirectorySync/index.tsx` and `app/scenes/Settings/DirectorySync/Overview.tsx`, and add it to `app/hooks/useSettingsConfig.ts` for people with the ability while the connection is on; include the new policies in the hook's dependency list (depends on T056)
- [X] T059 [US1] Create `app/scenes/Settings/DirectorySync/Connection.tsx`: provider with help text, base URL and one-time token with Copy, replace token, and revoke the previous token now (FR-003) (depends on T058)
- [X] T060 [US1] Create `app/scenes/Settings/DirectorySync/Log.tsx` with a paginated list of time, method, path, status and duration (depends on T058)

**Checkpoint**: Quickstart scenario 1 passes. The connection works but cannot change anyone yet

---

## Phase 4: User Story 2 - A new joiner is ready on day one (Priority: P1)

**Goal**: The IdP creates or matches a person with the right role, and a welcome email gets them in, even with SSO only.

**Independent Test**: Provision a person into an SSO-only workspace, open the email on two devices, and confirm both get in. Groups are added by US4. Quickstart scenario 2.

### Tests for User Story 2

- [X] T061 [P] [US2] Test `server/utils/scim/patch.test.ts`, `server/utils/scim/path.test.ts` and `server/utils/scim/normalize.test.ts` against every row of the R21 table
- [X] T062 [P] [US2] Test user writes in `server/routes/scim/users.test.ts`: create, case-insensitive match, retried create, each 409 case, email rules, inactive create, unknown role, full rollback, a change visible in the next list request (FR-014), exactly one welcome email, and FR-030 (Admin not granted or removed, Admin email not changed, implicit updates to an Admin accepted)
- [X] T063 [P] [US2] Test recorded Okta, Entra, JumpCloud and OneLogin request sequences in `server/routes/scim/compatibility.test.ts` (FR-012)
- [X] T064 [P] [US2] Test `server/utils/evaluateDirectoryRole.test.ts` for explicit role, mapped roles, default role, and admin control on and off (data-model.md "Role evaluation")
- [X] T065 [P] [US2] Test `server/routes/auth/welcome.test.ts`: info has no side effect, no `GET`, CSRF required, first use without a code, atomic concurrent first use, later use with a code, code single use and attempt limit, each invalidation in FR-041, one error for all failures, and no `welcome_links` token in queued props or logs
- [X] T066 [P] [US2] Extend `server/commands/userProvisioner.test.ts` with SSO sign-in to a directory-managed account (identity linked; name, email and existing avatar kept) and with concurrent SCIM create and SSO sign-in giving one account

### People

- [X] T067 [P] [US2] Implement the path parser in `server/utils/scim/path.ts` and PATCH application to one in-memory state in `server/utils/scim/patch.ts` (R2, contracts/scim-api.md "PATCH")
- [X] T068 [US2] Implement `server/utils/scim/normalize.ts`: IdP deviations, primary email, name order, boolean text, and dropping `password` (FR-016). Add the user body schemas to `server/routes/scim/schema.ts` (R21) (depends on T067)
- [X] T069 [P] [US2] Implement the pure function in `server/utils/evaluateDirectoryRole.ts` (R7), following the order in FR-023 and including the explicit-role refusals of FR-030
- [X] T070 [US2] Implement create, match, replace and patch in `server/commands/directoryUserWriter.ts`: one transaction, R4 lock order, re-read connection, write only differences, single retry on deadlock or serialization errors. Emit `users.create`, `users.update`, and `users.promote` or `users.demote`. Respect data-model.md `users.directoryExternalId`, `users.directoryRole` and `users.email`. Leave `active` changes on existing accounts to T089 (R5, R7, FR-013, FR-015 to FR-017) (depends on T068, T069)
- [X] T071 [US2] After commit, schedule `UploadUserAvatarTask` from `server/commands/directoryUserWriter.ts` without failing the request. Skip people who chose their own photo, and verify private addresses are refused (R10, FR-017) (depends on T070)
- [X] T072 [US2] Add `POST`, `PUT` and `PATCH` for `/Users` in `server/routes/scim/users.ts`, responding with state read after commit (depends on T070)
- [X] T073 [P] [US2] Take the `user-email:<teamId>:<email>` lock before lookup and creation in `server/commands/userInviter.ts` and `server/commands/userProvisioner.ts`. In the latter, also keep directory-managed name and email, and set an avatar only when there is none (F10, F14, R10)

### Welcome links and email changes

- [X] T074 [P] [US2] Add a purpose and an atomic consume to `server/utils/VerificationCode.ts` without changing email sign-in, and extend `server/utils/VerificationCode.test.ts` with concurrent use (R17)
- [X] T075 [P] [US2] Add the `email` claim to `getEmailSigninToken` in `server/models/User.ts` and require it to match in `getUserForEmailSigninToken` in `server/utils/jwt.ts`, with tests in `server/utils/jwt.test.ts` (R18). Tokens issued before the deploy have no claim: accept them until their 10 minutes run out
- [X] T076 [US2] Create `server/commands/welcomeLinkCreator.ts`, which revokes older links and issues one only for people who have never signed in (FR-038, FR-041) (depends on T017)
- [X] T077 [P] [US2] Create `server/emails/templates/DirectoryWelcomeEmail.tsx`, `DirectoryEmailChangedEmail.tsx` and `DirectoryEmailChangedNoticeEmail.tsx` in the same folder. Props carry only the link ID; the token is derived in `beforeSend`, which also reloads the recipient. The notice to the old address has no sign-in link (F12, FR-037, FR-042). Add template tests that check the queued props
- [X] T078 [P] [US2] Create `server/emails/templates/WelcomeCodeEmail.tsx`, which reads the code from Redis in `beforeSend`
- [X] T079 [US2] From `server/commands/directoryUserWriter.ts`, schedule the messages in `afterCommit`: welcome on create or match of a never-signed-in person, none for inactive creates, and both change emails on an email change. An email change also revokes welcome links and deletes the old address's verification code (FR-019, FR-037, FR-042) (depends on T070, T076, T077)
- [X] T080 [US2] Stop `server/queues/processors/UserCreatedProcessor.ts` from sending a second welcome email to directory-created people, and extend `server/queues/processors/UserCreatedProcessor.test.ts` (F11)
- [X] T081 [US2] Implement `welcomeLinks.info` and `welcomeLinks.sendCode` in `server/routes/api/welcomeLinks/welcomeLinks.ts` with `schema.ts` and `index.ts`, register them in `server/routes/api/index.ts`, and apply the limits in contracts/settings-api.md "Welcome links" (depends on T074, T078)
- [X] T082 [US2] Implement `POST /auth/welcome` in `server/routes/auth/welcome.ts` and register it in `server/routes/auth/index.ts`: lock the person, then the link; check validity; claim first use or consume the code; sign in (FR-038, FR-039) (depends on T074, T076)
- [X] T083 [US2] Revoke welcome links in `signIn()` in `server/utils/authentication.ts` for every service other than `welcome` (depends on T076)
- [X] T084 [US2] Create the accessible page `app/scenes/Welcome.tsx` (account, workspace, **Continue**, code field, link to normal sign-in when invalid; token removed from the address bar on load) and route `/welcome` in `app/routes/index.tsx` before the authenticated routes (FR-040) (depends on T081, T082)

### Job title

- [X] T085 [P] [US2] Return `jobTitle` from `server/presenters/user.ts`, add it to `app/models/User.ts`, and show it in `app/scenes/Settings/Profile.tsx` and `app/components/UserHoverCard.tsx`. Update the affected presenter snapshots (FR-017)

**Checkpoint**: Quickstart scenario 2 passes

---

## Phase 5: User Story 3 - A leaver loses access in one step (Priority: P1)

**Goal**: One deactivation ends all access, survives reactivation, and never overrides an admin. Managed fields become read-only.

**Independent Test**: Deactivate a person who has a session, an open document, an API key and an authorized app. All four stop within 60 seconds. Quickstart scenario 3.

### Tests for User Story 3

- [X] T086 [P] [US3] Test `server/commands/directoryUserSuspender.test.ts`: `jwtSecret` rotated, OAuth authentications and codes deleted, welcome links and codes revoked, memberships and content kept, admin suspension not lifted, last admin refused, and two concurrent deactivations of the last two admins leaving one
- [X] T087 [P] [US3] Extend `server/routes/scim/users.test.ts` with deactivation by `PUT`, `PATCH` and `DELETE`, a repeated `DELETE`, omitted `active`, `active: false` in the response after an admin suspension, and old session, app token and collaboration token refused after reactivation
- [X] T088 [P] [US3] Test read-only enforcement in `server/models/User.test.ts` and `server/routes/api/users/users.test.ts`: every route that can change name, email or role, self and admin, connection on, off and `SCIM_ENABLED=false`

### Implementation for User Story 3

- [X] T089 [US3] Implement suspend and reactivate in `server/commands/directoryUserSuspender.ts` in one transaction, setting data-model.md `users.suspendedByConnectionId`, and emitting `users.suspend` or `users.activate` with the request start time in `data` (R9, FR-020, FR-021, FR-043) (depends on T070)
- [X] T090 [US3] Call it from `server/commands/directoryUserWriter.ts` for `active` changes, so one request stays one transaction, and add `DELETE /Users/:id` in `server/routes/scim/users.ts` (depends on T089)
- [X] T091 [US3] Map the "at least one admin" refusal of the `User` hook to `400 mutability` in `server/utils/scim/errors.ts` and `server/routes/scim/middlewares/errors.ts`, without matching on message text (FR-022) (depends on T090)
- [X] T092 [US3] Send the welcome message after commit on reactivation, using `server/commands/welcomeLinkCreator.ts` from `server/commands/directoryUserSuspender.ts` (FR-037, FR-038) (depends on T089)
- [X] T093 [US3] Record `scim.suspend_latency` to commit in `server/commands/directoryUserSuspender.ts` and to connection close in `server/collaboration/AuthenticationExtension.ts` (FR-058, SC-001) (depends on T089)
- [X] T094 [US3] Add the managed-field `BeforeUpdate` hook, with the internal `directorySync` option, to `server/models/User.ts`. It loads the connection only when name, email or role changes. Pass the option from the directory commands (R10, data-model.md "Rules" for `users`) (depends on T070)
- [X] T095 [US3] Refuse managed name, email and role changes with a message naming the IdP in `users.update`, both `users.updateEmail` routes and `users.update_role`, and clear `suspendedByConnectionId` in `users.suspend` and `users.activate`, in `server/routes/api/users/users.ts` (depends on T094)
- [X] T096 [US3] Add `updateProfileFields` and `updateRole` to `server/policies/user.ts` with tests in `server/policies/user.test.ts`. Load what the policy needs with the user, not with a query in the policy (depends on T094)
- [X] T097 [US3] Add the `directory`, `suspendedByDirectory` and `suspendedAt` fields to `server/presenters/user.ts`, visible only to the people named in contracts/settings-api.md "Changed routes", without a query per person in `users.list` (depends on T095)
- [X] T098 [US3] Show "Managed by <IdP>" and "Suspended by <IdP>" with the time in `app/scenes/Settings/components/UsersTable.tsx`, hide unavailable actions in `app/actions/definitions/users.tsx` and `app/menus/UserMenu.tsx`, and make name and email read-only with the reason in `app/scenes/Settings/Profile.tsx` (depends on T096, T097)

**Checkpoint**: Quickstart scenario 3 passes. **This is the first point at which a design partner may connect**

---

## Phase 6: User Story 4 - Roles and groups come from the directory (Priority: P2)

**Goal**: Pushed groups exist in Outline, their membership decides roles, and an admin can hand admin rights to the directory.

**Independent Test**: Push `Contractors` and `Outline-Admins`, map them, move people, and check roles and access. Quickstart scenario 4.

### Tests for User Story 4

- [X] T099 [P] [US4] Test `server/routes/scim/groups.test.ts`: create, name clash with a manual group, repeated create without an external ID, long name, each member operation, unknown member rolls back, member who is a guest or suspended is still returned, delete, and 1,000 members in one transaction
- [X] T100 [P] [US4] Test `server/routes/api/directoryRoleMappings/directoryRoleMappings.test.ts`: permissions for old and new Admin roles, a group of another connection or of SSO sync refused, audit events, and re-evaluation scheduled after commit
- [X] T101 [P] [US4] Test `server/queues/tasks/EvaluateDirectoryRolesTask.test.ts` and `server/queues/tasks/EvaluateDirectoryRolesChunkTask.test.ts`: only differences updated, safe to repeat, admins protected while control is off, last admin kept with a warning, and a concurrent SCIM write not overwritten
- [X] T102 [P] [US4] Extend `server/commands/groupsSyncer.test.ts` and `server/routes/api/groups/groups.test.ts`: SSO sync with the same external ID leaves a directory group unchanged, and all group routes refuse edits while the connection is on and allow them when off

### Groups

- [X] T103 [P] [US4] Create `server/presenters/scimGroup.ts` and add the group body schemas and member path handling to `server/routes/scim/schema.ts` and `server/utils/scim/patch.ts`, per contracts/scim-api.md "Group"
- [X] T104 [US4] Extend `server/utils/scim/resolver.ts` with group lookup and set-based member lookup (depends on T103)
- [X] T105 [US4] Implement `server/commands/directoryRoleUpdater.ts`: evaluate a set of locked people, save only differences with `users.promote` or `users.demote`, and derive `group_users` from `external_group_members`. Becoming a guest removes all group memberships, as `users.update_role` does; leaving Guest restores the directory ones (F8, R6, R7). The route-only refusal of guests on a workspace domain does not apply to the directory
- [X] T106 [US4] Implement create, rename, member changes and delete in `server/commands/directoryGroupWriter.ts` with set-based differences and all affected people locked in ID order before the first update. Delete also removes the `external_groups` row and so its mapping. Emit the existing `groups.*` events. Respect data-model.md `external_groups.name` and `external_groups.externalId` (FR-025, FR-026, FR-028) (depends on T104, T105)
- [X] T107 [US4] Implement all `/Groups` endpoints in `server/routes/scim/groups.ts` and register them in `server/routes/scim/index.ts` (depends on T106)
- [X] T108 [US4] Include `groups` in `server/presenters/scimUser.ts` without a query per person, and make `server/commands/directoryUserWriter.ts` use `directoryRoleUpdater` with mapped roles (depends on T105)
- [X] T109 [US4] Treat a directory group as external only while its connection is on, refuse `externalId` changes, support `source: "directory"`, and remove the `external_groups` row when an admin deletes a directory group while the connection is off, in `server/routes/api/groups/groups.ts`, `server/policies/group.ts`, `server/presenters/group.ts` and `server/presenters/externalGroup.ts` (FR-002, FR-026)

### Role mapping and admin control

- [X] T110 [US4] Implement `server/queues/tasks/EvaluateDirectoryRolesTask.ts` (one set-based query, high priority) and `server/queues/tasks/EvaluateDirectoryRolesChunkTask.ts` (up to 250 people, shared directory lock), maintaining data-model.md `directory_connections.protectedAdminId` (R8, SC-010) (depends on T105)
- [X] T111 [US4] Implement `directoryRoleMappings.list`, `.create`, `.update` and `.delete` in `server/routes/api/directoryRoleMappings/directoryRoleMappings.ts` with `schema.ts` and `index.ts`, plus `server/presenters/directoryRoleMapping.ts`, and register them in `server/routes/api/index.ts`. Writes take the exclusive lock (depends on T110)
- [X] T112 [US4] Add `defaultRole` to `directorySync.update`, add `directorySync.updateAdminControl` (turning on clears both tokens), require an admin for tokens while control is on, and add the last-admin warning to `.overview`, in `server/routes/api/directorySync/directorySync.ts` and `server/models/DirectoryConnection.ts`. Extend `directorySync.test.ts` (FR-024, FR-029, FR-032) (depends on T110)
- [X] T113 [US4] Allow admins to grant or remove Admin for managed people while control is off in `users.update_role` in `server/routes/api/users/users.ts`, in `server/policies/user.ts` and in the hook in `server/models/User.ts`. Removal applies the evaluated role. Test in `server/routes/api/users/users.test.ts` (FR-031) (depends on T105)
- [X] T114 [P] [US4] Create `app/models/DirectoryRoleMapping.ts` and `app/stores/DirectoryRoleMappingsStore.ts`, and register the store in `app/stores/RootStore.ts`
- [X] T115 [US4] Create `app/scenes/Settings/DirectorySync/Roles.tsx` and add its tab: default role, mapping table, and admin control with the warning in contracts/settings-api.md "UI". Admin options are only for admins (depends on T111, T112, T114)
- [X] T116 [US4] Show directory groups as managed and offer the "directory" source in `app/models/Group.ts`, `app/scenes/Settings/components/GroupSourceFilter.tsx`, `app/scenes/Settings/components/GroupsTable.tsx`, `app/scenes/Settings/components/GroupMembersTable.tsx` and `app/scenes/Settings/components/GroupDialogs.tsx`, including when `createdBy` is missing (depends on T109)

**Checkpoint**: Quickstart scenario 4 passes

---

## Phase 7: User Story 5 - Helpdesk runs the connection without admin rights (Priority: P2)

**Goal**: An admin lets a Member run Directory Sync, and that Member cannot become an admin through it.

**Independent Test**: Grant the permission, use every action, then try each escalation path. Quickstart scenario 5.

### Tests for User Story 5

- [X] T117 [P] [US5] Test each allowed action and each refusal of FR-032, FR-034 and SC-008 as a directory manager, including with a token they generated, in `server/routes/api/directorySync/directoryManager.test.ts`
- [X] T118 [P] [US5] Test granting, removing, and automatic loss on suspension, demotion and promotion, with no return afterwards, in `server/models/User.test.ts` and `server/routes/api/users/users.test.ts`

### Implementation for User Story 5

- [X] T119 [US5] Add a `BeforeUpdate` hook in `server/models/User.ts` that clears data-model.md `users.isDirectoryManager` when the person is suspended or stops being a Member, and sets `directory_connections.tokenReplacementRequestedAt` if a token exists (FR-033, FR-036)
- [X] T120 [US5] Implement `users.updateDirectoryManager` in `server/routes/api/users/users.ts` and `server/routes/api/users/schema.ts` with the `updateDirectoryManager` ability in `server/policies/user.ts`. It records `users.update` with changes, and removal requests token replacement (depends on T119)
- [X] T121 [US5] Return `isDirectoryManager` to admins and the person themselves from `server/presenters/user.ts`, and add the "token should be replaced" warning to `directorySync.overview` in `server/routes/api/directorySync/directorySync.ts` (depends on T119)
- [X] T122 [US5] Add Allow and Stop managing directory sync to `app/actions/definitions/users.tsx`, `app/menus/UserMenu.tsx`, `app/models/User.ts` and `app/stores/UsersStore.ts` (depends on T120, T121)
- [X] T123 [US5] Check `app/scenes/Settings/DirectorySync/` and `app/hooks/useSettingsConfig.ts` as a directory manager: page visible, admin-only controls hidden or explained, no other new settings page (depends on T122)

**Checkpoint**: Quickstart scenario 5 passes

---

## Phase 8: User Story 6 - Troubleshoot a failed sync (Priority: P2)

**Goal**: Find, read and download a failed request without exposing a credential.

**Independent Test**: Send a failing update with a password and a bearer token, find it, download it, and confirm only the secrets are missing. Quickstart scenario 6.

### Tests for User Story 6

- [X] T124 [P] [US6] Test `server/routes/api/directorySyncLogs/directorySyncLogs.test.ts`: every filter and combination, exact email and external ID match, access by role and workspace, admin access after turning off, and a download equal to the filtered `info` entries that stops on disconnect
- [X] T125 [P] [US6] Test `server/queues/tasks/CleanupDirectorySyncDataTask.test.ts` for each retention rule in data-model.md, partitions, and repeating until done

### Implementation for User Story 6

- [X] T126 [US6] Add filters to `directorySyncLogs.list` and add `directorySyncLogs.info` in `server/routes/api/directorySyncLogs/directorySyncLogs.ts`, `schema.ts` and `server/presenters/directorySyncLog.ts`. Combine filters with `Op.and` (FR-054)
- [X] T127 [US6] Add `directorySyncLogs.download` in `server/routes/api/directorySyncLogs/directorySyncLogs.ts`: a streamed JSON array using keyset batches up to the request time, aborted on disconnect, recorded as `directorySync.download_log` (FR-054, FR-057) (depends on T126)
- [X] T128 [P] [US6] Implement `server/queues/tasks/CleanupDirectorySyncDataTask.ts` as a daily partitioned `CronTask` for logs over 30 days, finished link operations, and expired links, welcome links and handover items (FR-055)
- [X] T129 [US6] Extend `app/scenes/Settings/DirectorySync/Log.tsx` and `app/stores/DirectorySyncLogsStore.ts` with filters, search, an entry view that marks redacted values, and Download with the current filter (depends on T126, T127)

**Checkpoint**: Quickstart scenario 6 passes

---

## Phase 9: User Story 7 - One change covers all the company's workspaces (Priority: P2)

**Goal**: After approval in each workspace, one deactivation or profile change applies in all of them.

**Independent Test**: With A linked to B but not C, deactivate a person who is in all three. Only A and B change. Quickstart scenario 7.

### Tests for User Story 7

- [X] T130 [P] [US7] Test `server/routes/api/directoryLinks/directoryLinks.test.ts`: permissions on both sides, code shown once, single use, expiry, one error for every failure, limits, same-workspace code, and events in both workspaces
- [X] T131 [P] [US7] Test `server/commands/directoryLinkApplier.test.ts`: order per target, retry, permanent failures, cancelled when the link ends, a crash between commit and apply, the 5-second budget, and one workspace's failure not affecting another
- [X] T132 [P] [US7] Test `server/routes/scim/links.test.ts`: R13 lookups and writes by linked ID, hidden fields, group members by linked ID, creation in the connected workspace, immediate 404 after removal, no onward links, admin email rule, and an unlinked third workspace that shares the domain

### Implementation for User Story 7

- [X] T133 [US7] Add request, approve and remove methods under the exclusive lock to `server/models/DirectoryLink.ts`. Approval and removal update data-model.md `users.profileDirectoryConnectionId` in the same transaction; removal cancels pending operations (R11, FR-046, FR-047)
- [X] T134 [US7] Implement `directoryLinks.list`, `.create`, `.preview`, `.approve` and `.delete` in `server/routes/api/directoryLinks/directoryLinks.ts` with `schema.ts` and `index.ts`, plus `server/presenters/directoryLink.ts`, and register them in `server/routes/api/index.ts` (depends on T133)
- [X] T135 [US7] Implement the outbox in `server/commands/directoryLinkApplier.ts`: write rows in the source transaction, with targets resolved by the old email, then apply each in its own transaction through the writer and suspender commands. Set `profileDirectoryConnectionId` on a target that lacks it, so accounts created there after approval become read-only too. Suspension in the linked workspace follows FR-021 and FR-022 there. Send no message to the person (R12, FR-045, FR-048, FR-051) (depends on T133)
- [X] T136 [US7] Extend `server/utils/scim/resolver.ts` to effective links for IDs, `userName` and work email only, and `server/presenters/scimUser.ts` to keep the requested ID and hide linked-only fields (R13, FR-049) (depends on T133)
- [X] T137 [US7] Call the applier from `server/commands/directoryUserWriter.ts` and `server/commands/directoryUserSuspender.ts`, create the connected account when it is missing, and return the error when the linked account is the only target. Accept linked IDs as members in `server/commands/directoryGroupWriter.ts` (R13, FR-050) (depends on T135, T136)
- [X] T138 [US7] Implement `server/queues/tasks/ApplyDirectoryLinkOperationsTask.ts` for retries and as an hourly sweep, with the `scim.link_operation` metric (depends on T135)
- [X] T139 [P] [US7] Create `server/emails/templates/DirectoryLinkFailureEmail.tsx`, which rechecks that the recipient is still an admin, and send it to the linked workspace's admins on a permanent failure from `server/commands/directoryLinkApplier.ts` (depends on T135)
- [X] T140 [US7] Add the failed-changes warning to `directorySync.overview` in `server/routes/api/directorySync/directorySync.ts` and failures to `directoryLinks.list` for both workspaces (depends on T134, T135)
- [X] T141 [P] [US7] Create `app/models/DirectoryLink.ts` and `app/stores/DirectoryLinksStore.ts`, and register the store in `app/stores/RootStore.ts`
- [X] T142 [US7] Create `app/scenes/Settings/DirectorySync/Workspaces.tsx` (cloud admins only) for requesting, showing the code once, status, failures and removal, and add its tab (depends on T134, T141)
- [X] T143 [US7] Add entering a code, the preview of what the other directory can see and change, the admin-email choice, approval and removal to `app/scenes/Settings/Authentication.tsx`. This is available on any plan (R11) (depends on T134, T141)

**Checkpoint**: Quickstart scenario 7 passes as automated tests

---

## Phase 10: User Story 8 - Hand over a leaver's integrations (Priority: P3)

**Goal**: Admins get 14 days of daily reminders to replace a leaver's keys and apps.

**Independent Test**: Deactivate a person who has a key and an app. Both fail at once, the email lists them, and Reassign leads to a new credential. Quickstart scenario 8.

### Tests for User Story 8

- [X] T144 [P] [US8] Test `server/routes/api/directoryHandover/directoryHandover.test.ts`: admins only, new owner rules, old key destroyed even after reactivation, item closed, and no secret in the response, event or email
- [X] T145 [P] [US8] Test `server/queues/tasks/DirectoryHandoverEmailTask.test.ts`: one email per admin per day, none when nothing is outstanding, none for expired items, and no duplicate on retry

### Implementation for User Story 8

- [X] T146 [US8] Record the leaver's API keys and one item per OAuth app before they are deleted, and close items on reactivation, in `server/commands/directoryUserSuspender.ts` in the same transaction. Applies in linked workspaces too. Extend `directoryUserSuspender.test.ts` (F7, R9)
- [X] T147 [US8] Implement `directoryHandover.list` and `.reassign` in `server/routes/api/directoryHandover/directoryHandover.ts` with `schema.ts` and `index.ts`, plus `server/presenters/directoryHandoverItem.ts`, and register them in `server/routes/api/index.ts` (FR-044) (depends on T146)
- [X] T148 [P] [US8] Create `server/emails/templates/DirectoryHandoverEmail.tsx` and `server/emails/templates/HandoverAssignedEmail.tsx`, both rechecking the recipient in `beforeSend`
- [X] T149 [US8] Implement the daily `server/queues/tasks/DirectoryHandoverEmailTask.ts`, using data-model.md `directory_handover_items.lastNotifiedAt` to prevent duplicates (depends on T146, T148)
- [X] T150 [P] [US8] Create `app/models/DirectoryHandoverItem.ts` and `app/stores/DirectoryHandoverStore.ts`, and register the store in `app/stores/RootStore.ts`
- [X] T151 [US8] Create `app/scenes/Settings/Handover.tsx` with name, type, scope, last use, days left and Reassign, and show it to admins in `app/hooks/useSettingsConfig.ts` while items are outstanding. The email links to it (depends on T147, T150)

**Checkpoint**: All stories work

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Success criteria that span stories, then enabling by default

- [X] T152 [P] Test lock order with real concurrent transactions in `server/routes/scim/concurrency.test.ts`: a group change against single deactivations, a mapping change against SCIM writes, and turning off or removing a link against a write in progress (R4)
- [X] T153 [P] Test that no secret reaches storage, events, queue payloads, server logs, error reports, downloads or emails after a full lifecycle in `server/routes/scim/security.test.ts`, and that no workspace's data is reachable without a link (SC-008, SC-009)
- [X] T154 [P] Review every changed list and presenter for a query per row, and check query plans for the `directory_sync_logs`, `users` and `external_group_members` lookups against the indexes in `server/migrations/`
- [X] T155 Run the four checks in `specs/001-directory-sync/quickstart.md` "Performance checks" with 9,000 people and 10 million log rows, and record the results in the pull request. If the log table misses its target, use the partitioning fallback in R15 (SC-001, SC-005, SC-010)
- [X] T156 Run quickstart scenarios 1 to 6 and 8 from `specs/001-directory-sync/quickstart.md` in a browser with the `verify-outline` skill, including mobile width and keyboard use of the new screens
- [X] T157 Run the "existing suites that must still pass" from `specs/001-directory-sync/quickstart.md`, then `yarn tsc`, `yarn lint` and `yarn format`
- [X] T158 Change the default of `SCIM_ENABLED` to `true` in `server/env.ts` and `.env.sample`, as FR-001 requires. Only after all other tasks except T159
- [ ] T159 Run the Okta and Entra SCIM suites and manual JumpCloud and OneLogin connections against a deployed instance, per `specs/001-directory-sync/quickstart.md` "Before general availability". Needs IdP accounts and a person; add a regression case to `server/routes/scim/compatibility.test.ts` for each deviation found (SC-002)

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup ─▶ Foundational ─▶ US1 ─▶ US2 ─▶ US3 ─┬─▶ US4 ─┬─▶ US5
                          │                 │        ├─▶ US7 ─┐
                          │                 └────────┼─▶ US8  │
                          └─▶ US6                    └────────┴─▶ Polish
```

- **Setup**: no dependencies
- **Foundational**: needs Setup, blocks every story

### User Story Dependencies

| Story    | Needs                                 | Why                                                                                                    |
| -------- | ------------------------------------- | ------------------------------------------------------------------------------------------------------ |
| US1 (P1) | Foundational                          |                                                                                                        |
| US2 (P1) | US1                                   | Users are written through the SCIM app and its tokens                                                  |
| US3 (P1) | US2                                   | Suspends people the directory manages; reuses the writer and welcome email                             |
| US4 (P2) | US3                                   | Role changes use the writer and the managed-field hook                                                 |
| US5 (P2) | US4                                   | Most refusals concern Admin mappings and admin control. The grant itself (T119 to T122) only needs US1 |
| US6 (P2) | US1                                   | Uses the log written since US1. Can run beside US2 to US5                                              |
| US7 (P2) | US3; T137 needs US4 for group members | Applies the same commands in other workspaces                                                          |
| US8 (P3) | US3                                   | Adds to the suspension transaction. Linked workspaces need US7                                         |

The stories build on one service, so they are independently **testable** but not all independently **buildable**.

### Within Each User Story

- Tests first, and they fail before the implementation
- Utilities, then commands, routes, client stores, screens
- Several tasks change the same files, so they are not marked [P]: `server/models/User.ts` (T018, T075, T094, T113, T119), `server/routes/api/users/users.ts` (T095, T113, T120), `server/commands/directoryUserWriter.ts` (T070, T071, T079, T090, T108, T137), `server/routes/api/index.ts`, `app/stores/RootStore.ts` and `app/hooks/useSettingsConfig.ts`. When stories run side by side, expect small merges in these

### Parallel Opportunities

- All of Setup; models T010 to T019; T024 to T029 once their dependencies are done
- All test tasks within a story
- US6 beside US2 to US5; US8 beside US4; US5 and US7 after US4

---

## Parallel Examples

```bash
# Foundational: models
Task: "T010 DirectoryConnection model"      Task: "T013 DirectoryLink model"
Task: "T015 DirectorySyncLog model"         Task: "T017 WelcomeLink model"

# User Story 1
Task: "T037 SCIM errors"   Task: "T038 filter parser"   Task: "T039 redaction"   Task: "T047 discovery"

# User Story 2
Task: "T067 path and PATCH"   Task: "T069 role evaluation"   Task: "T074 VerificationCode"   Task: "T077 emails"

# User Story 3
Task: "T086 suspender tests"   Task: "T087 SCIM deactivation tests"   Task: "T088 read-only tests"

# User Story 4
Task: "T099 group tests"   Task: "T100 mapping tests"   Task: "T103 group presenter"   Task: "T114 mapping store"

# User Story 5
Task: "T117 manager refusal tests"   Task: "T118 grant and loss tests"

# User Story 6
Task: "T124 log route tests"   Task: "T125 cleanup tests"   Task: "T128 cleanup task"

# User Story 7
Task: "T130 link route tests"   Task: "T131 applier tests"   Task: "T132 linked ID tests"   Task: "T141 links store"

# User Story 8
Task: "T144 handover tests"   Task: "T145 email task tests"   Task: "T148 emails"   Task: "T150 handover store"
```

---

## Implementation Strategy

### MVP First

1. Setup and Foundational
2. US1, then stop and validate with quickstart scenario 1. This is the smallest demonstrable increment, but it cannot provision anyone
3. US2 and US3. **Together with US1 this is the smallest release a design partner may use**: people can be created and removed, and SCIM cannot affect admin rights

### Incremental Delivery

1. US4 completes "the directory is the source of truth"
2. US5 and US6 let helpdesk run and debug it
3. US7 and US8 come late, because the departures from the PRD still need product review and affect these most. Confirm them before starting T133 and T146
4. Polish, then T158 enables the feature for self-hosted installs

In the cloud, `TeamFlag.DirectorySync` hides unfinished work. Self-hosted installs have no flag, so `SCIM_ENABLED` stays `false` until T158.

---

## Notes

- Commit after each task or logical group, and stop at any checkpoint to validate
- After changing a route or model, run only its own test file with `yarn test <path>`
- If a task and a design document disagree, the design document wins; fix the task
