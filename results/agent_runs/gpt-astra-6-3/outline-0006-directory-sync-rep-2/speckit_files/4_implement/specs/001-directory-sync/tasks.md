# Tasks: Directory Sync

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [persistence](data-model.md), [SCIM](contracts/scim.md), [management](contracts/management.md) and [acceptance procedure](quickstart.md).

Paths start at the repository root. Run adjacent [P] tasks together after preceding prerequisites. Use the acceptance scenarios as verification gates. For descriptive fields in data-model.md, citations retain the table’s wording after the entity name.

## Phase 1 — Setup

- [X] T001 Verify Node and Yarn against package.json and prepare disposable PostgreSQL, Redis and mail capture following specs/001-directory-sync/quickstart.md.
- [X] T002 Define typed provider presets, role extension, SCIM envelopes and secret-free management DTOs with separate issuance results in shared/types/directorySync.ts following both contracts.

## Phase 2 — Foundational prerequisites

- [X] T003 Generate additive migrations with Yarn Sequelize CLI in server/migrations/ for all records and indexes in specs/001-directory-sync/data-model.md. Preserve existing teams and accounts, verify upgrade and rollback on populated fixtures and register models as added in server/models/index.ts.
- [X] T004 [P] Implement connection and slot associations in server/models/DirectoryConnection.ts and server/models/DirectoryToken.ts per data-model.md § DirectoryConnection.teamId, DirectoryConnection.creatorId, DirectoryConnection.enabled, DirectoryConnection.provider, DirectoryConnection.defaultRole, DirectoryConnection.mappingRevision, DirectoryConnection.lastRequestAt, DirectoryToken.connectionId, DirectoryToken.slot, DirectoryToken.digest, DirectoryToken.createdAt, DirectoryToken.expiresAt.
- [X] T005 [P] Implement account defaults, local lookup and scoped links in server/models/User.ts and server/models/DirectoryPerson.ts per data-model.md § User.title, User.delegation, User.welcome generation counter, User.teamId, User.email, DirectoryPerson.userId, DirectoryPerson.connectionId, DirectoryPerson.externalId, DirectoryPerson.explicitRole.
- [X] T006 [P] Model pending work in server/models/DirectoryEffect.ts and transactional invalidation in server/models/DirectoryVersion.ts per data-model.md § DirectoryVersion.teamId, DirectoryVersion.revision, DirectoryEffect.transition ID, DirectoryEffect.kind, DirectoryEffect.target, DirectoryEffect.revision, DirectoryEffect.dueAt, DirectoryEffect.completion, DirectoryEffect.retry state.
- [X] T007 Implement idempotent dispatch, nonfatal afterCommit scheduling, overdue recovery and stale revision checks in server/queues/tasks/DirectoryEffectTask.ts and server/commands/directoryEffect.ts.
- [X] T008 Implement injected UTC rollout checks in server/env.ts and server/policies/team.ts using research.md pilot IDs and authoritative plans supplied by deployment, failing closed on missing cloud evidence. Separate admin, enabled manager and surviving admin handover abilities.
- [X] T009 Establish transaction and event context in server/commands/directoryMutation.ts with ordered locks, under-lock credential and eligibility checks, atomic revision bumps, rollback and Directory sync source plus connection attribution. Wire contextual events in server/models/index.ts.

**Gate** Migrate both environments and verify disabled defaults, policy boundaries and retry recovery before story work.

## Phase 3 — US1 Connect a directory and delegate operations (P1, MVP)

**Goal** Let a delegate establish and verify one connection without broader administration.

- [X] T010 [P] [US1] Implement locked issuance, rotation, disablement and fresh enablement in server/commands/directoryConnection.ts per contracts/management.md. Persist digests only, audit the actor, fence stale jobs and retain assignments and suspensions.
- [X] T011 [P] [US1] Implement indexed evidence in server/models/DirectoryEntry.ts per data-model.md § DirectoryEntry.teamId, DirectoryEntry.connectionId, DirectoryEntry.provider, DirectoryEntry.receivedAt, DirectoryEntry.method, DirectoryEntry.resource, DirectoryEntry.path, DirectoryEntry.query, DirectoryEntry.headers, DirectoryEntry.request, DirectoryEntry.response, DirectoryEntry.status, DirectoryEntry.durationMs, DirectoryEntry.normalized request search text.
- [X] T012 [P] [US1] Implement recursive masking in server/logging/directorySync.ts before serialization, search or error reporting, preserving unexpected shapes and filtering nested credentials, token patterns, URL values and password PatchOp paths.
- [X] T013 [US1] Mount /scim/v2 before browser middleware in server/services/web.ts and server/routes/scim/index.ts. Implement both media types, bounded parsing, uniform bearer failures, atomic rolling limits via Redis.ephemeralClient, Retry-After and SCIM errors per contracts/scim.md.
- [X] T014 [US1] Implement authenticated discovery lists and detail routes in server/routes/scim/discovery.ts including the Outline extension and accurate capability flags for deployed operations.
- [X] T015 [US1] Wrap all outcomes in server/routes/scim/evidence.ts with pre-validation capture, bounded independent masked writes, last contact and sanitized operational telemetry. Count unknown attempts without tenant entries. Schedule indexed nightly deletion in server/queues/tasks/PurgeDirectoryEntriesTask.ts.
- [X] T016 [US1] Register APP-only validated setEnabled, delegate, info, generate, rotate and recent logs in server/routes/api/index.ts and server/routes/api/directorySync/index.ts. Reauthorize each call, scope IDs, apply no-store and present counts, rolling errors and unexpired masked entries in server/presenters/directorySync.ts.
- [X] T017 [US1] Implement permission-aware state, refresh and revocation cleanup in app/stores/DirectorySyncStore.ts and register in app/stores/RootStore.ts. Keep secrets out of stores.
- [X] T018 [P] [US1] Add eligible admin toggle and delegation warning with revocation in app/scenes/Settings/Authentication.tsx and app/scenes/Settings/Users.tsx.
- [X] T019 [P] [US1] Register gated navigation in app/hooks/useSettingsConfig.ts and build responsive Overview in app/scenes/Settings/DirectorySync.tsx with all five presets, guides, badges, statistics, separate copy actions, transient issuance display and 500 ms setup polling.

**Independent check** Follow quickstart steps 1–2 with Entra discovery. Confirm evidence within one second, no redisplay, denied unrelated settings, immediate revocation, minute 59/60 boundaries, second rotation, request 51 and disablement.

## Phase 4 — US2 Start work on day one (P1)

**Goal** Provision or link people and deliver direct workspace access.

- [X] T020 [P] [US2] Build typed Users normalization and ordered patch validation in server/routes/scim/usersSchema.ts per contracts/scim.md including provider variants, ignored passwords, replacement omissions, read-only groups and explicit role validation.
- [X] T021 [P] [US2] Implement bound equality filters, escaped values, projection, totals and UUID pagination in server/routes/scim/list.ts. Implement primary-read revision vectors and scoped 600-second maximum list reuse with Redis failure bypass in server/commands/directoryList.ts.
- [X] T022 [US2] Implement direct domain joins, stable local-first fallback and restricted sibling projections in server/commands/directoryCompany.ts. Share team locks and version bumps with local email and domain writers in server/models/User.ts and server/models/TeamDomain.ts.
- [X] T023 [US2] Implement transactional create, equivalent retry, replacement and patch in server/commands/directoryPerson.ts. Match exact folded local email, preflight all pre-change matches and conflicts, propagate only authorized profile fields, enforce last-admin protection and resolve local override or default. Reject unsupported activity transitions until US3.
- [X] T024 [US2] Guard profile, pending address confirmation, role and SSO writes in server/models/User.ts and server/commands/userProvisioner.ts while retaining verified identity linking, trusted directory writes and restored local control on disable.
- [X] T025 [US2] Wire Users list, individual reads and writes in server/routes/scim/users.ts and server/presenters/scimUser.ts with canonical metadata, location, membership projection, sibling ID rules, fresh detail and contract statuses.
- [X] T026 [US2] Queue generation-bound creation and address effects in server/commands/directoryPerson.ts and handle stale suppression and safe SSO-style photo imports in server/queues/tasks/DirectoryEffectTask.ts. Avoid welcome on active linking.
- [X] T027 [US2] Implement reusable signed grants in server/commands/directoryGrant.ts and workspace mail variants in server/emails/DirectoryWelcomeEmail.tsx per contracts/management.md and data-model.md transition rules.
- [X] T028 [US2] Add protected grant redemption in server/routes/auth/index.ts with current identity and generation checks, fixed seven-day expiry, normal session and fixed home redirect, generic failures, no caching, referrers or logged grants.
- [X] T029 [US2] Expose title in server/presenters/user.ts and app/models/User.ts. Restrict management metadata to Members and disable owned edits in app/scenes/Settings/Users.tsx and app/scenes/Settings/Profile.tsx.

**Independent check** Run quickstart step 3. Verify two-device home and collection access, exact expiry, stale address rejection, first SSO linking, single delivery and zero changes or mail on sibling conflict.

## Phase 5 — US3 Offboard and reinstate across workspaces (P1)

**Goal** End interactive access promptly while preserving bounded integration continuity.

- [X] T030 [P] [US3] Model episodes in server/models/DirectorySuspension.ts per data-model.md § DirectorySuspension.userId, DirectorySuspension.originating connection, DirectorySuspension.provider, DirectorySuspension.startedAt, DirectorySuspension.episode, User.suspendedAt.
- [X] T031 [P] [US3] Model credential ownership and pending indexes in server/models/DirectoryHandover.ts per data-model.md § DirectoryHandover.episode, DirectoryHandover.teamId, DirectoryHandover.ownerId, DirectoryHandover.ApiKey, DirectoryHandover.OAuthAuthentication, DirectoryHandover.original scopes, DirectoryHandover.permission ceiling, DirectoryHandover.deadline, DirectoryHandover.recipientId, DirectoryHandover.disposition, DirectoryHandover.resolvedAt.
- [X] T032 [US3] Implement locked snapshot, transfer, revocation, expiry and cancellation in server/commands/directoryHandover.ts with active local recipient checks, preserved audit IDs and exclusive day-14 cutoff.
- [X] T033 [US3] Preserve eligible integrations in server/queues/processors/UserSuspendedProcessor.ts and server/queues/processors/UserDemotedProcessor.ts. Enforce exact credential, owner, scope, permission ceiling and recipient intersection on use in server/middlewares/authentication.ts and refresh descendants in server/routes/oauth/index.ts. Deny new grants.
- [X] T034 [US3] Implement atomic suspension and explicit reinstatement across direct matches in server/commands/directorySuspension.ts. Preserve content, surviving edges and manual holds, rotate JWT secrets, invalidate grants, snapshot once and reconcile handovers and welcome effects.
- [X] T035 [US3] Wire local DELETE and provider activity updates in server/routes/scim/users.ts and server/commands/directoryPerson.ts. Deny suspended sign-ins in server/routes/auth/index.ts and prevent omitted active from reinstating.
- [X] T036 [US3] Publish post-commit disconnects across nodes in server/queues/processors/WebsocketsProcessor.ts and server/queues/processors/CollaborationAuthorizationProcessor.ts with active-session rechecks at most 30 seconds apart in server/services/websockets.ts and server/services/collaboration.ts.
- [X] T037 [US3] Expose admin-only handovers and POST reassign after disablement in server/routes/api/directorySync/index.ts. Add authenticated review in app/scenes/Settings/DirectorySync.tsx and suspension provider/time in app/scenes/Settings/Users.tsx.
- [X] T038 [US3] Schedule daily outstanding lists and independent expiry cleanup in server/queues/tasks/DirectoryHandoverTask.ts with authenticated review links in server/emails/DirectoryHandoverEmail.tsx.

**Independent check** Run quickstart step 4 on A/B/C/D. Time disconnects, verify D isolation, repeated suspension, manual holds, transfer limits, offline deadline enforcement and early reinstatement without restored removed grants.

## Phase 6 — US4 Keep access aligned with assignments (P1)

**Goal** Mirror pushed groups and resolve workspace roles deterministically.

- [X] T039 [P] [US4] Implement scoped links and pair integrity in server/models/DirectoryGroup.ts and server/models/GroupUser.ts per data-model.md § DirectoryGroup.groupId, DirectoryGroup.connectionId, DirectoryGroup.externalId, DirectoryGroup.displayName, GroupUser.groupId, GroupUser.userId.
- [X] T040 [P] [US4] Implement preconfigured mappings in server/models/DirectoryMapping.ts per data-model.md § DirectoryMapping.connectionId, DirectoryMapping.externalId, DirectoryMapping.UserRole.
- [X] T041 [US4] Implement override, strongest mapping and default resolution from current edges in server/commands/directoryRole.ts and integrate with server/commands/directoryPerson.ts. Preserve last-admin invariants and invalidate affected lists.
- [X] T042 [US4] Implement atomic group reconciliation in server/commands/directoryGroup.ts with batched local reference validation including suspended users, set differences, contextual deletions, grant and mapping cleanup, immediate role recomputation and idempotent retries.
- [X] T043 [US4] Wire Groups CRUD, shared list handling, final-state ordered PatchOp validation and fresh responses in server/routes/scim/groups.ts and server/presenters/scimGroup.ts. Update discovery in server/routes/scim/discovery.ts.
- [X] T044 [US4] Protect pushed names and edges and bump versions on local and SSO changes in server/models/Group.ts, server/models/GroupUser.ts, server/commands/groupsSyncer.ts and server/queues/tasks/SyncUserGroupsTask.ts.
- [X] T045 [US4] Add validated updateRoles with actor audit and transactional revision intent in server/routes/api/directorySync/index.ts. Dispatch high-priority paged reviews with revision fencing, retry and oldest-work monitoring in server/queues/tasks/DirectoryRoleTask.ts.
- [X] T046 [US4] Add Roles editor with duplicate identifier checks in app/scenes/Settings/DirectorySync.tsx and managed edit restrictions in app/scenes/Settings/Groups.tsx.

**Independent check** Run quickstart step 5. Verify override removal, mapped precedence, fallback within one minute, immediate grant loss, rejected local edits, 256-character rejection, atomic 1,000-change batches and cache races.

## Phase 7 — US5 Diagnose provisioning failures (P2)

**Goal** Inspect and download identical, scoped diagnostic evidence.

- [X] T047 [P] [US5] Implement combined status/class, method, resource and literal normalized request search in server/commands/directoryEntries.ts with team/filter-bound snapshot, descending time/ID cursor and strict 30-day read cutoff.
- [X] T048 [P] [US5] Build accessible expandable masked details and filter controls in app/scenes/Settings/DirectoryLogs.tsx using shared/types/directorySync.ts.
- [X] T049 [US5] Route logs and streaming JSON export through the same query and presenter in server/routes/api/directorySync/index.ts and server/presenters/directorySync.ts. Ignore page limits for export, recheck authority and stop on disconnect.
- [X] T050 [US5] Connect snapshot paging and download in app/stores/DirectorySyncStore.ts and app/scenes/Settings/DirectorySync.tsx. Reset on filter or workspace changes and preserve setup polling.

**Independent check** Run quickstart step 6 across two teams. Compare every page with export, inspect masked failures by external ID and verify revocation, exact cutoff, purge and logging outage behavior.

## Phase 8 — Polish and cross-cutting verification

- [X] T051 Complete low-cardinality metrics in server/logging/directorySync.ts for provider/status, latency percentiles, cache reuse, suspension delay and evidence failures. Record first authenticated success per eligible team for adoption reporting.
- [X] T052 Run focused Vitest regressions, type and lint checks from specs/001-directory-sync/quickstart.md plus formatting and responsive keyboard checks across all settings screens. Repeat disablement during writes and queued reviews.
- [ ] T053 Execute specs/001-directory-sync/quickstart.md step 7 on staging. Record four provider results, partner walkthroughs, 90-page UUID parity, cycle and burst timings, suspension median below 5s, p99 below 60s and every disconnect within 60s.
- [ ] T054 Verify release gates in specs/001-directory-sync/plan.md including authoritative pilot and plan inputs, readers and workers before writes, rollback preserving handovers and suspensions, May freeze and June GA. Assign follow-up measurement of SC-001 and SC-003 against spec.md cohorts and quarters.

## Dependencies and execution order

Setup → foundation → US1 → US2 → US3 → US4 → US5 → final verification is the suggested delivery order. US3 and US4 both require US2 but can proceed independently against seeded fixtures. US5 requires only US1. Merge shared route, store and settings edits serially. Repeat suspended membership removal after integrating US3 and US4.

## Parallel examples

| Story | Concurrent tasks |
| --- | --- |
| US1 | T010, T011 and T012 |
| US2 | T020 and T021 |
| US3 | T030 and T031 |
| US4 | T039 and T040 |
| US5 | T047 and T048 |

## Implementation strategy

Validate US1 first as a connection and discovery MVP in a disposable environment. Keep incomplete provisioning out of production. Deliver onboarding next, integrate lifecycle and group changes, then verify full diagnostics. Run each independent check before advancing and repeat all checks on the integrated build. Use the planned test paths in quickstart.md when available. The specification requests acceptance checks without prescribing a new automated suite.


## Implementation verification

- Local validation used Node 22.20.0, Corepack Yarn 4.18.0, disposable PostgreSQL and Redis, and a mocked mail transport. Migrations were applied, rolled back and reapplied. The existing group membership primary key already covers both IDs.
- Directory revisions use transactional PostgreSQL triggers to cover local, bulk and SSO writes. Role and photo jobs use the shared durable effect dispatcher. Session rechecks run in the existing collaboration authentication extension and WebSocket service. The existing suspension event consumers publish the disconnects.
- The deployment supplies SCIM_PILOT_IDS as comma-separated immutable workspace UUIDs and SCIM_PLANS as comma-separated UUID=Business or UUID=Enterprise entries. No production values were supplied. A missing cloud match denies provisioning.
- Set DIRECTORY_SCALE_TEST=1 for the opt-in SCIM integration test. Two local runs returned the same ordered 9,000 UUIDs in 90 pages in 7.817 and 6.056 seconds. A 1,000-member group was accepted and a replacement containing an invalid reference rolled back. This sequential local run does not certify the staging burst or disconnect budgets.
- Release verification remains open. Deploy schema, readers and workers before enabling writes. Verify pilot identities and authoritative plan input before March 15, 2027. Freeze on May 7. Gate June 1 GA on provider validators, partner walkthroughs, staging latency and live disconnect measurements. Disable processing and revoke both token slots during rollback while keeping suspension and handover enforcement deployed.
- Proposed reporting owners are Product Analytics for SC-001 (first authenticated success among eligible Business and Enterprise workspaces over 100 members by GA + 90 days) and Support Operations for SC-003 (Q3 2027 offboarding tickets against Q2 2027). External owners and deployment readiness have not been confirmed.
- The integrated local run passed 199 tests across 11 suites. The separate management run passed all three tests, including disablement racing a write. Worker tests verified stale role jobs and mail generations. TypeScript, server compilation, Vite production build and formatting passed. Oxlint reported warnings and no errors.
- The built client was served to local Chromium 140 with a test session and mocked mail transport. Authentication, Users, Groups, Profile and Directory sync fit 375 px and 1,280 px viewports and accepted Tab focus. The test server did not host the real-time socket services. Cross-node disconnect timing remains a staging check.
