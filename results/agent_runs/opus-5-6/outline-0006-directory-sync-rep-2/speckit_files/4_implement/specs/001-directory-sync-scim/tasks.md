---
description: "Task list for Directory Sync (SCIM 2.0 provisioning)"
---

# Tasks: Directory Sync (SCIM 2.0 provisioning)

**Input**: Design documents from `/specs/001-directory-sync-scim/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md) (R1–R21), [data-model.md](./data-model.md), [contracts/scim.md](./contracts/scim.md), [contracts/app-api.md](./contracts/app-api.md), [quickstart.md](./quickstart.md)

**Tests**: Included. The plan's "Testing Focus" names tests that must exist, and `AGENTS.md` requires collocated tests for business logic. Write each story's tests first and see them fail.

**Organization**: Tasks are grouped by user story, in priority order. The two P3 stories follow the plan's delivery order: US8, then US7.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files). Where a [P] task names a dependency, it becomes parallel once that task is done
- **[Story]**: The user story the task belongs to
- Paths are relative to the repository root

## Rules for every task

- Follow `AGENTS.md`: no `any`, JSDoc on exports, no new Markdown files, no manual translation strings. A server test that uses `vi.mock` starts with `// @vitest-isolate true`.
- Field names written as `table.column` refer to the definition of that field in `data-model.md`, which is the only source for its type, nullability, length, allowed values and uniqueness.
- Every read and write filters by the connection's team. An id from another workspace gets the same answer as an unknown id.
- Lock in the order given in R13. Never update the `directory_connections` row while handling a SCIM request.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration, shared types and logging that the later phases use

- [X] T001 [P] Add `SCIM_ENABLED` (default `true`, exposed to the client with `@Public`) to `server/env.ts` and document it in `.env.sample`
- [X] T002 [P] Add the `DirectoryProvider` enum with display names in `shared/types/team.ts`, exported from `shared/types/index.ts`, and add `PlanFeature.DirectorySync` in `shared/types/plans.ts`. Confirm in `shared/utils/PlanHelper.ts` that Business and Enterprise include it and Legacy does not (R19)
- [X] T003 [P] Add `DirectorySyncValidation` to `shared/validations.ts`: body size, member changes, page sizes, filter value length, title and photo URL lengths, link and token lifetimes (R2, R14, R16, R21)
- [X] T004 [P] Add the `"scim"` category to `server/logging/Logger.ts` and a `distribution` method to `server/logging/Metrics.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, availability, audit support and the governance rules

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema

- [X] T005 Create the migration `server/migrations/20261228090000-create-directory-sync-tables.js` with the 12 new tables, foreign keys, unique constraints and new-table indexes from data-model.md ("New tables" and "Indexes"), in one transaction with a working `down`
- [X] T006 Create the migration `server/migrations/20261228090100-add-directory-sync-to-users.js` adding, as defined in data-model.md, `users.title`, `users.suspendedByConnectionId` (foreign key added `NOT VALID`, then validated) and `users.canManageDirectorySync` (depends on T005)
- [X] T007 Create the migration `server/migrations/20261228090200-add-directory-sync-users-indexes.js` adding the two `users` indexes from data-model.md with `CONCURRENTLY`, outside a transaction (depends on T006)

### Models

T009–T018 depend on T008 and can then run in parallel.

- [X] T008 Create `server/models/DirectoryConnection.ts` with these fields as defined in data-model.md: `directory_connections.teamId`, `directory_connections.provider`, `directory_connections.enabledAt`, `directory_connections.defaultRole`, `directory_connections.welcomeSigninEnabled`, `directory_connections.rolesVersion`, `directory_connections.rolesAppliedVersion`, `directory_connections.createdById`. Add getters for "enabled" and for the effective welcome sign-in setting
- [X] T009 [P] Create `server/models/DirectoryToken.ts` with these fields as defined in data-model.md: `directory_tokens.connectionId`, `directory_tokens.hash`, `directory_tokens.last4`, `directory_tokens.expiresAt`, `directory_tokens.revokedAt`, `directory_tokens.adminApprovedById`, `directory_tokens.adminApprovedAt`, `directory_tokens.createdById`, `directory_tokens.lastActiveAt`. Include token generation, `match` and `findByToken` in the format of R2, and `@SkipChangeset` on credential columns
- [X] T010 [P] Create `server/models/DirectoryUser.ts` with these fields as defined in data-model.md: `directory_users.connectionId`, `directory_users.userId`, `directory_users.externalId`, `directory_users.active`, `directory_users.suppliedRole`, `directory_users.photoUrl`
- [X] T011 [P] Create `server/models/DirectoryGroup.ts` and `server/models/DirectoryGroupMember.ts` with these fields as defined in data-model.md: `directory_groups.connectionId`, `directory_groups.groupId`, `directory_groups.externalId`, `directory_groups.displayName`, `directory_group_members.directoryGroupId`, `directory_group_members.userId`
- [X] T012 [P] Create `server/models/DirectoryRoleMapping.ts` with these fields as defined in data-model.md: `directory_role_mappings.connectionId`, `directory_role_mappings.directoryGroupId`, `directory_role_mappings.groupName`, `directory_role_mappings.role`, `directory_role_mappings.createdById`
- [X] T013 [P] Create `server/models/DirectoryWorkspaceLink.ts` with these fields as defined in data-model.md: `directory_workspace_links.sourceTeamId`, `directory_workspace_links.targetTeamId`, `directory_workspace_links.codeHash`, `directory_workspace_links.codeExpiresAt`, `directory_workspace_links.requestedById`, `directory_workspace_links.acceptedById`, `directory_workspace_links.acceptedAt`, `directory_workspace_links.endedAt`, `directory_workspace_links.endedById`, `directory_workspace_links.endReason`
- [X] T014 [P] Create `server/models/DirectoryPropagation.ts` with these fields as defined in data-model.md: `directory_propagations.sequence`, `directory_propagations.linkId`, `directory_propagations.sourceUserId`, `directory_propagations.matchEmail`, `directory_propagations.operation`, `directory_propagations.payload`, `directory_propagations.adminApproved`, `directory_propagations.requestedAt`, `directory_propagations.status`, `directory_propagations.attempts`, `directory_propagations.error`
- [X] T015 [P] Create `server/models/DirectoryProblem.ts` with these fields as defined in data-model.md: `directory_problems.teamId`, `directory_problems.connectionId`, `directory_problems.type`, `directory_problems.userId`, `directory_problems.dedupeKey`, `directory_problems.details`, `directory_problems.lastNotifiedAt`, `directory_problems.resolvedAt`, `directory_problems.resolvedById`. Add `report` (insert or reuse the unresolved row, and say whether to notify) and `resolve` statics
- [X] T016 [P] Create `server/models/DirectorySyncLog.ts` with these fields as defined in data-model.md: `directory_sync_logs.connectionId`, `directory_sync_logs.method`, `directory_sync_logs.path`, `directory_sync_logs.resource`, `directory_sync_logs.query`, `directory_sync_logs.status`, `directory_sync_logs.durationMs`, `directory_sync_logs.requestHeaders`, `directory_sync_logs.requestBody`, `directory_sync_logs.responseBody`, `directory_sync_logs.rejectedReason`, `directory_sync_logs.identifiers`
- [X] T017 [P] Create `server/models/DirectoryWelcomeLink.ts` with these fields as defined in data-model.md: `directory_welcome_links.userId`, `directory_welcome_links.connectionId`, `directory_welcome_links.kind`, `directory_welcome_links.parentId`, `directory_welcome_links.email`, `directory_welcome_links.tokenHash`, `directory_welcome_links.directSignin`, `directory_welcome_links.expiresAt`, `directory_welcome_links.redeemedAt`, `directory_welcome_links.revokedAt`. Add `revokeForUser` and `revokeForConnection` statics that take a transaction
- [X] T018 [P] Create `server/models/DirectoryHandoverItem.ts` with these fields as defined in data-model.md: `directory_handover_items.teamId`, `directory_handover_items.formerOwnerId`, `directory_handover_items.kind`, `directory_handover_items.apiKeyId`, `directory_handover_items.oauthClientId`, `directory_handover_items.name`, `directory_handover_items.scope`, `directory_handover_items.lastActiveAt`, `directory_handover_items.credentialExpiresAt`, `directory_handover_items.expiresAt`, `directory_handover_items.newOwnerId`, `directory_handover_items.newApiKeyId`, `directory_handover_items.reassignedById`, `directory_handover_items.reassignedAt`, `directory_handover_items.completedAt`, `directory_handover_items.lastNotifiedAt`
- [X] T019 Export the new models from `server/models/index.ts`, and add `buildDirectoryConnection`, `buildDirectoryToken`, `buildDirectoryUser` and `buildDirectoryGroup` to `server/test/factories.ts` (depends on T008–T018)

### Availability, audit and governance

- [X] T020 Add `AuthenticationType.SCIM`, the `directory*` and `users.directory_manager_changed` event types to `server/types.ts`; add those names plus `groups.add_user` and `groups.remove_user` to `AUDIT_EVENTS` in `shared/utils/EventHelper.ts`; and handle the new names in the exhaustive switch in `plugins/webhooks/server/tasks/DeliverWebhookTask.ts` by ignoring them (contracts/app-api.md "Audit events")
- [X] T021 [P] Add `TeamFlag.DirectorySync` to `server/models/Team.ts` for the staged rollout (R19)
- [X] T022 Write failing tests in `server/models/helpers/DirectorySyncHelper.test.ts`: availability on self-hosted, each cloud plan, without the rollout flag and with `SCIM_ENABLED=false`; every governance result (`full`, `profile`, none), including the batch version and sync turned off
- [X] T023 Implement `server/models/helpers/DirectorySyncHelper.ts` with `isAvailable`, `governance`, its batch version, `isGroupGoverned` and effective links, from "Rules used across the feature" in data-model.md (depends on T019, T021, T022)
- [X] T024 [P] Write failing tests for governed writes in `server/models/User.test.ts`, `server/models/Group.test.ts` and a new `server/models/GroupUser.test.ts`: refused for each protected field and for membership create, update and delete; allowed with `AuthenticationType.SCIM` or `directoryBypass`; allowed when sync is off; no governance query when no protected field changed
- [X] T025 Add to `server/models/User.ts` the fields `users.title`, `users.suspendedByConnectionId` and `users.canManageDirectorySync` as defined in data-model.md; `UserFlag.WelcomeSigninOnly`; the governance hook (R10) with the message "Managed by <IdP>"; the hook that clears `users.canManageDirectorySync`; and the additions to `removeIdentifyingInfo` described in data-model.md (depends on T023, T024)
- [X] T026 Add the governance hooks to `server/models/Group.ts` (name, delete) and `server/models/GroupUser.ts` (create, update, delete), leaving collection and document access unaffected, and pass `directoryBypass` in `server/queues/processors/UserDeletedProcessor.ts` (depends on T023, T024)
- [X] T027 [P] Make directory events visible in the audit log: include null-actor events with `authType` `scim` when `auditLog` is set in `server/routes/api/events/events.ts`, return an actor named "Directory sync" from `server/presenters/event.ts`, handle it in `app/models/Event.ts`, and test all of it in `server/routes/api/events/events.test.ts` (R18; depends on T020)
- [X] T028 [P] Delete the new tables' rows, with `directory_sync_logs` in batches, in `server/commands/teamPermanentDeleter.ts`, and cover this in `server/commands/teamPermanentDeleter.test.ts` (depends on T019)

**Checkpoint**: Migrations run up and down, governed records cannot be changed by any route, and existing tests pass

---

## Phase 3: User Story 1 - Connect a directory (Priority: P1) 🎯 MVP

**Goal**: An admin turns on Directory Sync, generates a token, and the IdP's connection test succeeds against that workspace only.

**Independent Test**: Turn on the feature, generate a token, call `GET /scim/v2/Users?count=1`, and see 200 and a redacted log row within a second. A second workspace's token sees only its own people (quickstart scenarios 1–3, 17, 18).

### Tests for User Story 1

- [X] T029 [P] [US1] Write tests in `server/routes/scim/index.test.ts`: identical 401 for missing, unknown, expired, revoked and turned-off tokens, and for session cookies, API keys and OAuth tokens; an `ol_scim_` token is refused by `/api` and `/mcp`; 404 when `SCIM_ENABLED=false`; discovery; 501 paths; `application/scim+json` bodies parse; malformed and oversized bodies; error format
- [X] T030 [P] [US1] Write tests in `server/routes/scim/users.test.ts` for reads: paging, `count=0`, stable order, each filter, `invalidFilter`, attribute selection, unmanaged and suspended people included, and alternating lookups from two workspaces
- [X] T031 [P] [US1] Write tests in `server/routes/scim/middlewares/limits.test.ts`: over 50 per second gives 429 with `Retry-After` for that connection only; applied when `RATE_LIMITER_ENABLED=false`; failed authentications limited per IP while valid tokens from that IP still pass
- [X] T032 [P] [US1] Write tests in `server/routes/scim/utils/DirectoryLogRedactor.test.ts`: authorization and cookie headers, nested credentials, key case and separators, `PATCH` paths and filters naming a credential, the live token echoed in any value; deep nesting and a key named `content` kept as sent
- [X] T033 [P] [US1] Write tests in `server/commands/directoryConnectionUpdater.test.ts`: turn on and off, rotation leaves one previous token for at most an hour, approval not inherited, revoke previous, turning off revokes tokens and welcome links, turning off waits for an in-flight write (separate transactions), and reseeding on turning on again (R20)
- [X] T034 [P] [US1] Write tests in `server/routes/api/directorySync/directorySync.test.ts` for `info`, `enable`, `disable`, `update`, `overview`, `createToken` and `revokePreviousToken`: admin allowed, plain member, viewer and guest refused, API key and OAuth refused, and token value returned only once

### Implementation for User Story 1

- [X] T035 [US1] Implement `server/commands/directoryConnectionUpdater.ts`: turn on (with R20 reseeding) and off, update, generate, rotate and revoke tokens under the R13 locks, with audit events (makes T033 pass)
- [X] T036 [P] [US1] Implement `server/policies/directorySync.ts` with team abilities `readDirectorySync` (admin or directory manager) and `manageDirectorySync` (admin), both requiring availability, and register it in `server/policies/index.ts`
- [X] T037 [P] [US1] Implement `server/presenters/directoryConnection.ts` and `server/presenters/directoryToken.ts`, never returning a hash or value, and export them from `server/presenters/index.ts`
- [X] T038 [US1] Implement `server/routes/api/directorySync/schema.ts`, `directorySync.ts` and `index.ts` for the endpoints in T034 with `AuthenticationType.APP`, and register the router in `server/routes/api/index.ts`. `createToken` accepts `approveAdminChanges` from admins only (depends on T035–T037)
- [X] T039 [P] [US1] Implement SCIM errors and the error middleware in `server/routes/scim/middlewares/errors.ts`: map application, database and unknown errors to the contract's table, reveal no internals, and report unexpected errors without request bodies or credentials
- [X] T040 [P] [US1] Implement `server/routes/scim/middlewares/auth.ts` (R2): header only, shape check first, one indexed query, availability check, and `ctx.auth.type` set to `AuthenticationType.SCIM`
- [X] T041 [P] [US1] Implement `server/routes/scim/middlewares/limits.ts` with both limiters from R3, and skip `/scim` in `defaultRateLimiter` in `server/main.ts` without letting a similar path such as `/scimitar` skip it
- [X] T042 [P] [US1] Implement `server/routes/scim/utils/DirectoryLogRedactor.ts`, which also extracts lower-case identifiers for search (R15; makes T032 pass)
- [X] T043 [US1] Implement `server/routes/scim/middlewares/log.ts` and `server/queues/tasks/DirectorySyncLogTask.ts`: after the response, insert the redacted entry, update `directory_tokens.lastActiveAt`, emit `scim.request`, `scim.duration` and `scim.lookup`, and write one `Logger.info("scim", …)` line whose path has non-UUID ids replaced. Queue only redacted entries on failure, and drain writes through `server/utils/ShutdownHelper.ts` (depends on T042)
- [X] T044 [P] [US1] Remove the query string from traced `/scim` URLs in `server/logging/tracer.ts`, and drop bodies and authorization headers from `/scim` error reports in `server/logging/sentry.ts`, with tests in `server/logging/tracer.test.ts` and `server/logging/sentry.test.ts`
- [X] T045 [P] [US1] Implement the `eq` filter parser and attribute selection in `server/routes/scim/utils/filter.ts` with tests in `server/routes/scim/utils/filter.test.ts` (R21)
- [X] T046 [P] [US1] Implement SCIM user, group, list and discovery output in `server/routes/scim/utils/presenter.ts` as in contracts/scim.md, reading memberships from `directory_group_members` in batches
- [X] T047 [US1] Implement `server/routes/scim/discovery.ts`, the list and get routes in `server/routes/scim/users.ts` and `server/routes/scim/groups.ts`, and their query schemas in `server/routes/scim/schema.ts` (depends on T045, T046)
- [X] T048 [US1] Assemble the app in `server/routes/scim/index.ts` in the order log, errors, auth, limits, body parsing, routes, and mount it at `/scim` beside `/mcp` in `server/services/web.ts` when `SCIM_ENABLED` is true (makes T029–T031 pass; depends on T039–T047)
- [X] T049 [P] [US1] Implement `server/queues/tasks/DirectorySyncMaintenanceTask.ts` (hourly) to turn off connections whose team lost eligibility, with `server/queues/tasks/DirectorySyncMaintenanceTask.test.ts` (R19; depends on T035)
- [X] T050 [P] [US1] Create `app/models/DirectoryConnection.ts` and `app/stores/DirectorySyncStore.ts` with actions for the T034 endpoints, and register the store in `app/stores/RootStore.ts`
- [X] T051 [US1] Add the Directory Sync section to `app/scenes/Settings/Authentication.tsx` using `app/scenes/Settings/components/DirectorySync/EnableDirectorySync.tsx`: IdP choice, on/off with confirmation, the warning to push role groups first, and that existing members come under directory control (depends on T050)
- [X] T052 [US1] Create `app/scenes/Settings/DirectorySync.tsx` with accessible tabs and `app/scenes/Settings/components/DirectorySync/Overview.tsx`: address and one-time token with copy controls, rotate, revoke previous, optional admin approval at generation, per-IdP help text and counts. Add the page to `app/hooks/useSettingsConfig.ts`, enabled by `readDirectorySync` (depends on T050)

**Checkpoint**: A connection test succeeds and is logged without secrets; workspaces are isolated

---

## Phase 4: User Story 2 - A leaver loses all access in one step (Priority: P1)

**Goal**: One request from the IdP suspends the person and ends every kind of access at commit.

**Independent Test**: With `buildDirectoryUser`, two sessions, an open document, an API key and a connected app, send `PATCH active:false` with no worker running, and confirm every credential is refused (quickstart scenarios 6–9). Does not need US3: people come from factories.

### Tests for User Story 2

- [X] T053 [P] [US2] Write tests in `server/commands/userDirectorySuspender.test.ts`: sessions, collaboration tokens, emailed links and codes, API keys, OAuth tokens and codes, and welcome links are all unusable at commit with no worker; handover items captured before deletion; quick reactivation revives none; both holds behave as in R8, including a legacy suspension with neither id
- [X] T054 [P] [US2] Write tests in `server/routes/scim/users.write.test.ts` for deactivation: `PATCH` with and without a path, `PUT`, `DELETE` and repeated `DELETE`, `active` as text, admin hold reported as `active: false`, unmanaged account adopted on write, an unlinked workspace's id gives 404, last admin gives 409 with one problem and one alert, and nothing starts after turning off
- [X] T055 [P] [US2] Write concurrency tests in `server/models/helpers/DirectoryRoleHelper.test.ts` with separate transactions: two admins deactivated at once leave one active. Cover the protected-person rules of R12 for reactivation and email changes
- [X] T056 [P] [US2] Write tests in `server/routes/scim/utils/patch.test.ts` for every `PATCH` form in contracts/scim.md, operation and attribute case, unknown attributes ignored, and all-or-nothing behavior

### Implementation for User Story 2

- [X] T057 [P] [US2] Implement the `PATCH` parser in `server/routes/scim/utils/patch.ts` (makes T056 pass)
- [X] T058 [P] [US2] Implement `server/routes/scim/middlewares/transaction.ts` (R13): `FOR SHARE` on the connection, recheck, up to two deadlock retries, and after a refusal a separate transaction that records the problem and alert
- [X] T059 [US2] Implement `server/models/helpers/DirectoryRoleHelper.ts` with the protected-person rules, the check for an admin-approved token, and the last-admin check. Admin gains and changes to protected people are refused for unapproved tokens from this task onward (R11, R12; makes T055 pass)
- [X] T060 [US2] Implement `server/commands/userDirectorySuspender.ts` for suspending and reactivating in the order given in R9, clearing the emailed code with `VerificationCode.delete` and emitting `scim.deprovision_duration` with scope `connected` (makes T053 pass)
- [X] T061 [US2] Create `server/commands/directoryUserProvisioner.ts` with adopt-on-write (R6) and activation changes, and add `PUT`, `PATCH` and `DELETE` to `server/routes/scim/users.ts` with body schemas in `server/routes/scim/schema.ts` (makes T054 pass; depends on T057–T060)
- [X] T062 [P] [US2] Create `server/emails/templates/DirectoryAdminAlertEmail.tsx` for last-admin refusals and suspended admins, rechecking in `beforeSend` that the recipient is still an active admin or directory manager, with a test in `server/emails/templates/DirectoryAdminAlertEmail.test.ts`
- [X] T063 [US2] Send the alerts through the after-refusal and after-commit steps in `server/routes/scim/middlewares/transaction.ts`, at most once per 24 hours for each open problem using `directory_problems.lastNotifiedAt` (depends on T058, T062)
- [X] T064 [US2] Update `users.suspend` and `users.activate` in `server/routes/api/users/users.ts` and the abilities in `server/policies/user.ts` so that each side changes only its own hold, `users.activate` is refused while a governing directory's hold applies, and an earlier `suspendedAt` is kept; test in `server/routes/api/users/users.test.ts` and `server/policies/user.test.ts`
- [X] T065 [US2] Return `title` for everyone, and `directory`, `suspendedAt`, suspension origin and `canManageDirectorySync` only to those listed in contracts/app-api.md, from `server/presenters/user.ts`. Load governance in batches for `users.list` in `server/routes/api/users/users.ts`, check that websocket and webhook payloads omit the restricted fields, and cover this in `server/presenters/user.test.ts`
- [X] T066 [P] [US2] Implement `directorySync.problems.list` and `.resolve` with `"dismiss"` in `server/routes/api/directorySync/directorySync.ts`, plus `server/presenters/directoryProblem.ts`, with tests in `server/routes/api/directorySync/directorySync.test.ts`
- [X] T067 [P] [US2] Create `app/components/ManagedByBadge.tsx`, add the new fields to `app/models/User.ts`, and show "Managed by <IdP>" and "Suspended by <IdP>" with the time in `app/scenes/Settings/components/UsersTable.tsx`; hide "Activate" where refused in `app/actions/definitions/users.tsx` (depends on T065)
- [X] T068 [US2] Create `app/models/DirectoryProblem.ts` and show unresolved problems in `app/scenes/Settings/components/DirectorySync/Overview.tsx` (depends on T066)

**Checkpoint**: Deactivation ends all access at commit, even with the workers stopped

---

## Phase 5: User Story 3 - A joiner is ready on day one (Priority: P1)

**Goal**: Assigning a person in the IdP creates or links their account, and a welcome email gets them in.

**Independent Test**: `POST /Users` for a new email and for an existing member's email in capitals. One account is created, one linked, one welcome email is sent, and its link signs the new person in once (quickstart scenarios 4, 5, 12).

### Tests for User Story 3

- [X] T069 [P] [US3] Write tests in `server/commands/directoryUserProvisioner.test.ts`: create, link ignoring case, pending invitation becomes managed, returning person reactivated on same email and identifier, conflicts of FR-017, reused email with a new identifier, duplicate matches, domain not in the allowed list, last admin linked and kept, email collision, and two simultaneous creates giving one account
- [X] T070 [P] [US3] Add `POST`, `PUT` and `PATCH` profile tests to `server/routes/scim/users.write.test.ts`: `userName` differing from the primary email, untyped emails, name precedence, omitted fields on `PUT`, `password` ignored and absent from the log row, unknown role refused, and nothing changed after an error
- [X] T071 [P] [US3] Write tests in `server/routes/auth/welcome.test.ts`: opening uses nothing; first redeem signs in; simultaneous redeems sign in once; `used` then `resend`; every recheck in contracts/app-api.md; revocation on suspension, email change, newer link and other sign-in; unknown tokens reveal nothing; CSRF enforced for signed-out visitors
- [X] T072 [P] [US3] Add tests to `server/commands/userProvisioner.test.ts`, `server/queues/tasks/UploadUserAvatarTask.test.ts` and `server/routes/api/users/users.test.ts`: SSO sign-in succeeds and keeps directory values, first SSO sign-in links to the provisioned account, and governed name, email, title and photo are refused on every endpoint

### Implementation for User Story 3

- [X] T073 [US3] Extend `server/commands/directoryUserProvisioner.ts` with creating, linking and updating under the advisory lock of R6, reporting `identifier_conflict` and `duplicate_email` problems (makes T069 pass)
- [X] T074 [US3] Add `POST` and profile updates to `server/routes/scim/users.ts` and `server/routes/scim/schema.ts` (makes T070 pass; depends on T073)
- [X] T075 [P] [US3] Skip governed fields in `server/commands/userProvisioner.ts` for both the known-authentication and matched-email paths, and do not send the generic `WelcomeEmail` for directory-managed people in `server/queues/processors/UserCreatedProcessor.ts`
- [X] T076 [P] [US3] Exclude directory-managed people from `server/queues/tasks/InviteReminderTask.ts` and from the `resendInvite` ability in `server/policies/user.ts`, with tests in `server/queues/tasks/InviteReminderTask.test.ts` and `server/policies/user.test.ts`
- [X] T077 [US3] Support directory photos in `server/queues/tasks/UploadUserAvatarTask.ts`: keep the previous photo on failure, ignore a job whose URL no longer equals `directory_users.photoUrl`, skip SSO photos for governed people, and use `directoryBypass` for the write; schedule it after commit from `server/commands/directoryUserProvisioner.ts` (makes T072's avatar tests pass)
- [X] T078 [P] [US3] Accept `title` in `users.update` in `server/routes/api/users/schema.ts` and `server/routes/api/users/users.ts`, limited as defined in data-model.md for `users.title`, and refuse governed fields and `users.updateEmail` (request and confirmation) before any email is sent
- [X] T079 [US3] Create `server/emails/templates/DirectoryWelcomeEmail.tsx`, `DirectoryEmailChangedEmail.tsx` and `DirectorySigninLinkEmail.tsx`. The job carries only the link id; `beforeSend` rechecks the person and creates the token (R16). Test each send path in `server/emails/templates/DirectoryWelcomeEmail.test.ts`
- [X] T080 [US3] Issue welcome and email-change links after commit from `server/commands/directoryUserProvisioner.ts` and `server/commands/userDirectorySuspender.ts`: on create and reactivation, never when linking an active account. Confirm that `server/queues/processors/UserUpdatedProcessor.ts` sends the old-address notice for directory changes, with a test in `server/queues/processors/UserUpdatedProcessor.test.ts` (depends on T079)
- [X] T081 [US3] Implement `server/routes/auth/welcome.ts` (`status`, `redeem`, `resend`) with a conditional `UPDATE` to claim a link, rate limits, and CSRF verification that also covers signed-out visitors, because `verifyCSRFToken` in `server/middlewares/csrf.ts` skips requests without a session cookie; register it in `server/routes/auth/index.ts` (makes T071 pass)
- [X] T082 [US3] In `signIn` in `server/utils/authentication.ts`, revoke the person's welcome links and clear `UserFlag.WelcomeSigninOnly` when the service is not `welcome`, and set the flag when it is and there was no earlier sign-in
- [X] T083 [US3] Accept `welcomeSigninEnabled` from admins only in `directorySync.update` in `server/routes/api/directorySync/directorySync.ts`, and add the control with its explanation (FR-043) to `app/scenes/Settings/components/DirectorySync/EnableDirectorySync.tsx`
- [X] T084 [US3] Implement `"same_person"` in `directorySync.problems.resolve` in `server/routes/api/directorySync/directorySync.ts` (admin only; deletes the `directory_users` row, FR-019), test it in `server/routes/api/directorySync/directorySync.test.ts`, and add the confirmation to `app/scenes/Settings/components/DirectorySync/Overview.tsx`
- [X] T085 [P] [US3] Create `app/scenes/Welcome.tsx` and its `/welcome` route in `app/routes/index.tsx`: read the token from the fragment, remove it from the address bar, and show the `ready`, `used` and `sso` states
- [X] T086 [P] [US3] Show title on `app/scenes/Settings/Profile.tsx` and `app/components/UserHoverCard.tsx`, and make governed fields read-only with `ManagedByBadge` on the profile and in the name and email actions in `app/actions/definitions/users.tsx`

**Checkpoint**: All P1 stories work: connect, join and leave

---

## Phase 6: User Story 4 - Groups and roles come from the directory (Priority: P2)

**Goal**: IdP groups become Outline groups, and mappings decide roles.

**Independent Test**: With an admin-approved token, push `Outline-Admins` and `Contractors`, map them to Admin and Guest, change memberships, and see roles and access change by the time each response arrives (quickstart scenarios 10–12).

### Tests for User Story 4

- [X] T087 [P] [US4] Write tests in `server/routes/scim/groups.test.ts`: create, rename, replace, patch, delete; same name as an existing group; name over 255 characters returned in full; guests and suspended people still reported; one invalid member among 1,000 changes nothing; over 1,000 gives 413; `excludedAttributes=members`; unlinked workspace's member and group ids; two simultaneous updates both kept
- [X] T088 [P] [US4] Extend `server/models/helpers/DirectoryRoleHelper.test.ts`: precedence of supplied, mapped and default roles; highest mapping wins; guest stays stable; deleted group's mapping goes inactive; every escalation path in R12 with an unapproved token, including adding an unmanaged person to an Admin-mapped group; an existing difference does not block unrelated updates (R11)
- [X] T089 [P] [US4] Write tests in `server/queues/tasks/DirectoryReconcileRolesTask.test.ts`: only people whose role differs are updated, a save during a running job is not lost, last admin kept, and one alert listing everyone affected
- [X] T090 [P] [US4] Add tests to `server/commands/groupsSyncer.test.ts`, `server/routes/api/groups/groups.test.ts` and `server/routes/api/users/users.test.ts`: directory groups untouched by sign-in sync, governed group and role changes refused, collection access still editable, and an unmanaged member of a directory group can be made a guest and back

### Implementation for User Story 4

- [X] T091 [US4] Add role resolution and synchronous application for affected people to `server/models/helpers/DirectoryRoleHelper.ts`, emitting `users.promote` and `users.demote` events (makes T088 pass)
- [X] T092 [US4] Implement `server/commands/directoryGroupUpdater.ts`: create, rename, replace, patch and delete groups; set-based membership changes; the `group_users` projection of R5; validation of all members before any write; role re-evaluation; collaboration and collection-cache invalidation after commit (depends on T091)
- [X] T093 [US4] Add `POST`, `PUT`, `PATCH` and `DELETE` to `server/routes/scim/groups.ts` and its schemas in `server/routes/scim/schema.ts` (makes T087 pass; depends on T092)
- [X] T094 [US4] Apply the Outline extension's `role`, stored in `directory_users.suppliedRole`, and re-project groups when a role crosses Guest, in `server/commands/directoryUserProvisioner.ts` (depends on T091, T092)
- [X] T095 [US4] Refuse governed roles in `users.update_role` in `server/routes/api/users/users.ts`, and for unmanaged members of directory groups remove or restore `group_users` with `directoryBypass` instead of failing on the hook
- [X] T096 [P] [US4] Skip directory groups in `server/commands/groupsSyncer.ts`, and return governed state from `server/policies/group.ts`, `server/presenters/group.ts` and `server/routes/api/groups/groups.ts`
- [X] T097 [US4] Implement `server/queues/tasks/DirectoryReconcileRolesTask.ts` as in R11, setting `directory_connections.rolesAppliedVersion` when finished (makes T089 pass; depends on T091)
- [X] T098 [US4] Implement `directorySync.groups`, `directorySync.mappings.*` and `defaultRole` in `server/routes/api/directorySync/directorySync.ts` and `schema.ts`, with `server/presenters/directoryRoleMapping.ts`; increment the roles version and schedule T097 after commit; only admins may touch a mapping whose old or new role is Admin. Test in `server/routes/api/directorySync/directorySync.test.ts`
- [X] T099 [US4] Extend `server/emails/templates/DirectoryAdminAlertEmail.tsx` to report admins added and removed, sent once per request or role update (FR-033)
- [X] T100 [P] [US4] Create `app/models/DirectoryRoleMapping.ts` and `app/scenes/Settings/components/DirectorySync/Roles.tsx` with the default role, mappings, inactive mappings flagged and Admin rows read-only for non-admins (depends on T098)
- [X] T101 [P] [US4] Show governed groups as read-only with `ManagedByBadge` in `app/scenes/Settings/components/GroupsTable.tsx`, `GroupDialogs.tsx` and `GroupMembersTable.tsx`, and disable the role actions for governed people in `app/actions/definitions/users.tsx`

**Checkpoint**: Groups and roles follow the directory, and no unapproved token can grant Admin

---

## Phase 7: User Story 5 - The helpdesk runs Directory Sync without admin rights (Priority: P2)

**Goal**: A trusted member can run Directory Sync but cannot gain Admin through it.

**Independent Test**: Grant the permission, complete every routine task as that member, then try each escalation route; all fail (quickstart scenario 13). Uses US4's mappings.

### Tests for User Story 5

- [X] T102 [P] [US5] Write tests in `server/policies/directorySync.test.ts` and `server/routes/api/directorySync/directorySync.test.ts` for the access column of contracts/app-api.md: every endpoint as admin, manager, member, viewer and guest; eligibility for `setManager`; permission lost at once on removal, role change and suspension, and not restored on reactivation; other admin endpoints still refused
- [X] T103 [P] [US5] Write an end-to-end escalation test in `server/routes/scim/escalation.test.ts`: with a manager's unapproved token, the Admin role, Admin-mapped group membership, reactivating an admin and changing an admin's email give 403, while a joiner, a leaver and removing an admin work; approval by an admin then allows them

### Implementation for User Story 5

- [X] T104 [US5] Implement `directorySync.setManager` and `directorySync.approveToken` in `server/routes/api/directorySync/directorySync.ts` and `schema.ts`, with audit events. Approval may cover the current or previous token and resolves `admin_approval_required` problems (makes T102 pass)
- [X] T105 [US5] Record `admin_approval_required` problems on refusals in `server/routes/scim/middlewares/transaction.ts` (makes T103 pass; depends on T104)
- [X] T106 [P] [US5] Extend `server/emails/templates/DirectoryAdminAlertEmail.tsx` for tokens generated by a directory manager, sent from `server/commands/directoryConnectionUpdater.ts`
- [X] T107 [P] [US5] Add **Allow to manage directory sync** and its removal to `app/actions/definitions/users.tsx` and `app/hooks/useUserMenuActions.tsx`, shown to admins for active Members
- [X] T108 [US5] Add the pending-approval banner and approve action to `app/scenes/Settings/components/DirectorySync/Overview.tsx`, and check that a directory manager sees the Directory sync page and no other admin page in `app/hooks/useSettingsConfig.ts` (depends on T104)

**Checkpoint**: Routine work needs no admin; admin changes need one admin's approval

---

## Phase 8: User Story 6 - Troubleshoot a failed sync (Priority: P2)

**Goal**: Find, read and download any request from the last 30 days.

**Independent Test**: Send a failing request with a password and an unknown attribute, find it by email and status, download it, and see everything except the secret (quickstart scenario 14).

### Tests for User Story 6

- [X] T109 [P] [US6] Write tests in `server/routes/api/directorySync/logs.test.ts`: each filter alone and combined, paging, exact email and identifier match, export equals the filtered list in the same shape, export recorded in the audit history, and another workspace's entries never returned
- [X] T110 [P] [US6] Write tests in `server/queues/tasks/CleanupDirectorySyncLogsTask.test.ts`: entries older than 30 days removed in batches until none remain, newer ones kept, and runs when sync is off

### Implementation for User Story 6

- [X] T111 [US6] Implement `directorySync.logs.list`, `.info` and `.export` in `server/routes/api/directorySync/logs.ts` with `server/presenters/directorySyncLog.ts`; stream the export with a keyset cursor and stop when the client disconnects (makes T109 pass)
- [X] T112 [P] [US6] Implement `server/queues/tasks/CleanupDirectorySyncLogsTask.ts` (daily) for log entries, and for finished rows of `directory_propagations` after 30 days (R15; makes T110 pass)
- [X] T113 [US6] Create `app/models/DirectorySyncLog.ts`, `app/stores/DirectorySyncLogsStore.ts` (registered in `app/stores/RootStore.ts`) and `app/scenes/Settings/components/DirectorySync/SyncLog.tsx` with filters, paging, details as plain text and **Download** (depends on T111)

**Checkpoint**: A specific failed request can be found and downloaded in under two minutes

---

## Phase 9: User Story 8 - Hand over a leaver's integrations (Priority: P3)

**Goal**: Admins see what stopped with a leaver and set up replacements. Items are already captured by T060.

**Independent Test**: Deactivate the owner of an API key and an app authorization, see both in the list, reassign the key and reveal it as the new owner (quickstart scenario 16).

### Tests for User Story 8

- [X] T114 [P] [US8] Write tests in `server/commands/directoryHandoverReassigner.test.ts`: scope and expiry copied, old key still refused, expired key or ineligible owner refused, new owner with a higher role than the former owner refused, value revealed once and only to the owner, two simultaneous reveals give one value, and app items completed when the owner authorizes the app
- [X] T115 [P] [US8] Write tests in `server/queues/tasks/DirectoryHandoverTask.test.ts`: one email a day even if the task runs twice, none without outstanding items, and none after 14 days

### Implementation for User Story 8

- [X] T116 [US8] Implement `server/commands/directoryHandoverReassigner.ts` (R17), refusing a new owner whose role is higher than the former owner's, because a key acts with its owner's rights and FR-046 allows no more access than the original (makes T114 pass)
- [X] T117 [US8] Implement `directorySync.handover.list`, `.reassign`, `.assigned` and `.reveal` in `server/routes/api/directorySync/handover.ts` with `server/presenters/directoryHandoverItem.ts`, and tests in `server/routes/api/directorySync/handover.test.ts` for access, for no secret in any response but `.reveal`, and for a workspace without its own connection (depends on T116)
- [X] T118 [US8] Mark app items completed when their new owner authorizes the app in `server/routes/oauth/index.ts` (depends on T116)
- [X] T119 [P] [US8] Create `server/emails/templates/DirectoryHandoverEmail.tsx` and `DirectoryHandoverAssignedEmail.tsx`, each rechecking its recipient in `beforeSend`, and send the second from `server/commands/directoryHandoverReassigner.ts`
- [X] T120 [US8] Implement `server/queues/tasks/DirectoryHandoverTask.ts` (daily), claiming a team through `directory_handover_items.lastNotifiedAt` (makes T115 pass; depends on T119)
- [X] T121 [P] [US8] Create `app/models/DirectoryHandoverItem.ts` and `app/scenes/Settings/components/DirectorySync/Handover.tsx` (admins only), and show items assigned to me with a one-time reveal in `app/scenes/Settings/APIAndAccess.tsx` (depends on T117)

**Checkpoint**: Stopped integrations can be replaced without reviving a leaver's credentials

---

## Phase 10: User Story 7 - One change covers all the company's workspaces (Priority: P3)

**Goal**: After admins on both sides agree, one directory change applies in each linked workspace.

**Independent Test**: Of three workspaces sharing a domain, link two and deactivate a person who is in all three; the third is untouched (quickstart scenario 15).

### Tests for User Story 7

- [X] T122 [P] [US7] Write tests in `server/routes/api/directorySync/links.test.ts`: code shown once, one generic error for invalid, expired and non-matching codes, shared domain required on acceptance, `.preview` returns only the name, either side can end the link, and removing the shared domain ends it
- [X] T123 [P] [US7] Write tests in `server/queues/tasks/DirectoryPropagationTask.test.ts`: deactivate, reactivate and profile; order kept for "change email, then deactivate"; roles and groups untouched; conditions rechecked when applied; own active connection wins; a hold set by another directory or admin is kept; last admin skipped and reported; email collision; unapproved token and a linked admin; one failing workspace does not stop others; a lost job is recovered
- [X] T124 [P] [US7] Write tests in `server/routes/scim/isolation.test.ts`: every SCIM route with ids, emails and members from an unlinked workspace that shares a domain answers exactly as for unknown values; a linked id resolves to the connected workspace's person; email lookup never returns a linked-only person

### Implementation for User Story 7

- [X] T125 [US7] Implement `directorySync.links.*` in `server/routes/api/directorySync/links.ts` with `server/presenters/directoryWorkspaceLink.ts`, `AuthenticationType.APP`, rate limits on `.preview` and `.accept`, and audit events in both workspaces
- [X] T126 [P] [US7] End links that no longer share a domain, with reason `domain`, from a destroy hook in `server/models/TeamDomain.ts`, tested in `server/models/TeamDomain.test.ts` (with T125, makes T122 pass)
- [X] T127 [US7] Write one `directory_propagations` row per effective link in the request's transaction from `server/commands/directoryUserProvisioner.ts` and `server/commands/userDirectorySuspender.ts`, and cancel pending rows on turning off in `server/commands/directoryConnectionUpdater.ts`
- [X] T128 [US7] Implement `server/queues/tasks/DirectoryPropagationTask.ts` (R14): high priority, per-person order, `userDirectorySuspender` for access, audit events and problems in the workspace concerned, unresolved failures also reported as `linked_failed` or `linked_email_conflict` in the connected workspace (FR-052), retries where useful, no welcome email, and `scim.deprovision_duration` with scope `linked` (makes T123 pass; depends on T127)
- [X] T129 [US7] Schedule T128 after commit and whenever a later SCIM write finds pending rows in `server/routes/scim/middlewares/transaction.ts`, and add the hourly sweep to `server/queues/tasks/DirectorySyncMaintenanceTask.ts` (depends on T128)
- [X] T130 [US7] Resolve ids from effectively linked workspaces in `server/routes/scim/users.ts` (FR-051; makes T124 pass)
- [X] T131 [P] [US7] Create `app/models/DirectoryWorkspaceLink.ts` and `app/scenes/Settings/components/DirectorySync/WorkspaceLinks.tsx`, and show it in `app/scenes/Settings/Authentication.tsx`, including in a workspace without its own connection; explain what the link permits before acceptance (depends on T125)

**Checkpoint**: All user stories work

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Hardening, performance and release checks

- [X] T132 [P] Record sanitized requests from Okta, Entra ID, JumpCloud and OneLogin in `server/test/fixtures/scim/` and replay them in `server/routes/scim/providers.test.ts`; build them from published IdP documentation if no test tenant is available, and say so in the file
- [X] T133 [P] Write a sweep in `server/routes/scim/secrets.test.ts` that sends known tokens and passwords through every route and error path, then finds none in log rows, exports, retry jobs, logger output or error reports (SC-008)
- [X] T134 [P] Write `server/scripts/directory-sync-load.ts` to seed 9,000 people and 50 groups and run the load check in quickstart.md
- [ ] T135 Run `server/scripts/directory-sync-load.ts` and record results for all five points of the quickstart load check in the pull request description. Then repeat the full check of 9,000 people every 40 minutes for 24 hours (SC-005). If log cleanup or lookups miss the target, apply the R15 partition fallback or adjust indexes in a new migration (depends on T134)
- [X] T136 [P] Check keyboard use, labels and mobile layout for the screens in `app/scenes/Settings/components/DirectorySync/` and `app/scenes/Welcome.tsx`
- [X] T137 Run `yarn tsc`, `yarn lint`, `yarn format` and the server tests touched by this feature, and fix what they find across `app/`, `server/`, `shared/` and `plugins/webhooks/`
- [X] T138 Run all 18 scenarios of `specs/001-directory-sync-scim/quickstart.md` in a real instance with the `verify-outline` skill (depends on T137)
- [ ] T139 Before general availability, run each IdP's published provisioning suite against a test tenant as described in `specs/001-directory-sync-scim/quickstart.md` (SC-002). Needs external accounts, so a person must do it

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup and blocks every story
- **User stories (Phases 3–10)**: Depend on Foundational, and on each other as below
- **Polish (Phase 11)**: Depends on the stories being released

### User Story Dependencies

```text
Setup → Foundational → US1 ─┬─→ US2 ─┬─→ US3 ─┬─→ US4 ──→ US5
                            │        │        └─→ US7
                            │        └─→ US8
                            └─→ US6
```

- **US1**: Needs only the foundation
- **US2**: Needs US1's authentication and request pipeline. Adds the write transaction and `PATCH` parser that US3 and US4 reuse
- **US3**: Extends the provisioner created in US2
- **US4**: Needs provisioned people from US3
- **US5**: Needs US4's mappings for its escalation tests. `setManager` and `approveToken` alone need only US1
- **US6**: Needs only US1, which already writes the log
- **US8**: Needs US2, which captures the items
- **US7**: Needs US2 and US3, whose changes it carries over

### Within Each User Story

- Tests first, failing, then models and helpers, commands, routes, email, and screens
- Several tasks extend `server/routes/api/directorySync/directorySync.ts`, `server/routes/scim/users.ts`, `server/commands/directoryUserProvisioner.ts` and `app/scenes/Settings/components/DirectorySync/Overview.tsx`. [P] does not cover two tasks that share one of these files: do those in ID order

### Parallel Opportunities

- All of Setup (T001–T004), and the models T009–T018 once T008 is done
- The test tasks at the start of each story, except where two extend the same file
- After US1, US6 can run beside US2. After US2, US8 can run beside US3. After US3, US7 can run beside US4

---

## Parallel Examples

```bash
# Foundational, after T008
Task: "T009 DirectoryToken model in server/models/DirectoryToken.ts"
Task: "T010 DirectoryUser model in server/models/DirectoryUser.ts"
Task: "T011 DirectoryGroup and DirectoryGroupMember models"
# … through T018

# US1: middleware and utilities in separate files
Task: "T039 errors.ts"   Task: "T040 auth.ts"     Task: "T041 limits.ts"
Task: "T042 DirectoryLogRedactor.ts"              Task: "T045 filter.ts"

# US2: tests, then T057 and T058 together
Task: "T053 userDirectorySuspender.test.ts"       Task: "T054 users.write.test.ts"
Task: "T055 DirectoryRoleHelper.test.ts"          Task: "T056 patch.test.ts"

# US3: independent changes
Task: "T075 userProvisioner.ts"  Task: "T076 InviteReminderTask.ts"  Task: "T085 Welcome.tsx"

# US4: tests
Task: "T087 groups.test.ts"  Task: "T088 DirectoryRoleHelper.test.ts"  Task: "T089 DirectoryReconcileRolesTask.test.ts"

# US5: after T104
Task: "T106 DirectoryAdminAlertEmail.tsx"         Task: "T107 users.tsx actions"

# US6: server list and cleanup
Task: "T111 logs.ts"                              Task: "T112 CleanupDirectorySyncLogsTask.ts"

# US8: tests, then emails beside routes
Task: "T117 handover.ts"                          Task: "T119 handover emails"

# US7: tests, then
Task: "T126 TeamDomain.ts hook"                   Task: "T127 outbox rows"
```

---

## Implementation Strategy

### MVP First

1. Complete Setup and Foundational
2. Complete US1, then stop and validate with a real IdP connection test. This is the smallest demonstrable step
3. Complete US2 and US3. The three P1 stories together are the smallest release worth giving to a design partner, because a connection alone changes nothing for them

### Incremental Delivery

1. P1 release: connect, leave, join
2. Add US4 and US5 together, so that helpdesk staff and role mappings arrive with their safeguards
3. Add US6 at any time after US1; it is the most useful addition during the pilot
4. Add US8 and US7
5. Finish Phase 11 before general availability

### Safety rules for partial releases

- Redaction (T042) ships before any log entry is stored
- The rule that Admin needs an approved token (T059) ships before roles or groups can change (US4)
- Handover items are captured from US2, so none are lost before the US8 screen exists

---

## Notes

### Decisions made while writing these tasks

No one was available to confirm these.

1. **Approval rule moved earlier.** The plan puts it in step 6 and says to refuse all admin changes until then. Here the check (T059) comes in US2, and an admin can approve a token when generating it from US1 (T038). US4 can then be tested on its own, and no release lacks the rule. Approving an existing token still arrives in US5.
2. **Handover needs an equal or lower role (confirm).** R17 copies scope and expiry, but an API key acts with its owner's rights, so moving a member's key to an admin would give it more access than FR-046 allows. T116 refuses that. The cost is that an admin cannot take over a member's key. Differences in collection access between two people of the same role remain, because key scopes cannot express them.
3. **Both holds at once.** R8 says each side lifts only its own hold; the contract refuses `users.activate` while the directory's hold applies. T064 follows the contract: the admin lifts theirs after the directory has lifted its own.
4. **Linked email changes.** A linked workspace's old-address notice is still sent, because it names that workspace. The new-address message with a sign-in link comes only from the connected workspace.

### Work found in the code that the plan does not list

- `DeliverWebhookTask` has an exhaustive event switch (T020)
- `UserCreatedProcessor` and `InviteReminderTask` would send people a second welcome or an invitation reminder (T075, T076)
- `verifyCSRFToken` skips signed-out visitors, who are the ones using welcome links (T081)
- `users.update_role` removes group memberships for new guests, which the new hook would block for unmanaged members of directory groups (T095)
- Traces and error reports can carry `/scim` query strings and bodies (T044)

### Sign-off still needed

The spec's changes to the PRD and the items marked **(confirm)** in research.md are not yet approved. Confirm spec decision 2 before T060, decisions 5 and 6 before T079, and decision 4 before T059 and T104.
