---
description: "Implementation tasks for inbound SCIM provisioning in Outline 1.16"
---

# Tasks: Directory Sync

Use [spec.md](spec.md) for acceptance criteria, [plan.md](plan.md) and [research.md](research.md) for implementation decisions, [data-model.md](data-model.md) for persistence, and the [provider](contracts/scim.md) and [management](contracts/management.md) contracts for wire behavior. Paths below are relative to the repository root. A [P] task can run alongside its indicated peer once their shared prerequisites are complete. Write the specified acceptance tests first and confirm they fail on the missing behavior.

## Phase 1 — Setup

- [X] T001 [P] Define shared provider, role, resource and operator response types for both contracts in shared/types/directorySync.ts, reusing existing workspace roles.
- [X] T002 [P] Add the deployment switch to server/env.ts and .env.sample and centralize directorySync eligibility in shared/utils/PlanHelper.ts and server/utils/directorySyncEligibility.ts. Implement self-host defaults, emergency off and dated cloud cohorts using verified team IDs and plan entitlements per FR-019.

## Phase 2 — Foundational prerequisites

- [X] T003 Generate additive Sequelize CLI migrations in server/migrations/ (first migration name: add-directory-sync-storage) and register corresponding models in server/models/index.ts. Implement all foreign keys, uniqueness, partial indexes, timestamps and workspace consistency from [data-model.md](data-model.md). Implement the following canonical fields. Extend server/models/User.ts and OAuth persistence, preflight live case-folded email duplicates with actionable abort, backfill stable legacy grant IDs, and verify upgrade from existing unmanaged data.
  - [data-model.md](data-model.md) — Connection.teamId, Connection.provider, Connection.enabled, Connection.createdById, Connection.defaultRole, Connection.lastRequestAt.
  - [data-model.md](data-model.md) — Token verifier.Connection FK, Token verifier.digest, Token verifier.slot, Token verifier.expiresAt.
  - [data-model.md](data-model.md) — Directory person.userId, Directory person.teamId, Directory person.connectionId, Directory person.externalId, Directory person.explicitRole, User.title, User.directory suspension source, User.provider, User.time, User.welcome version, User.email.
  - [data-model.md](data-model.md) — Directory group.groupId, Directory group.connectionId, Directory group.teamId, Directory group.externalId, GroupUser.group, GroupUser.user.
  - [data-model.md](data-model.md) — Mapping.connection, Mapping.group, Mapping.role, Grant.team, Grant.user, Grant.granting admin, Grant.time, Connection.configuration generation.
  - [data-model.md](data-model.md) — Handover.Suspension episode, Handover.team, Handover.original owner, Handover.API key ID, Handover.stable OAuth grant ID, Handover.suspendedAt, Handover.expiresAt, Handover.status, Handover.assignee, Handover.completion time.
  - [data-model.md](data-model.md) — Diagnostic.Request UUID, Diagnostic.connection attribution, Diagnostic.team, Diagnostic.connection, Diagnostic.provider, Diagnostic.start time, Diagnostic.method, Diagnostic.resource, Diagnostic.path, Diagnostic.query, Diagnostic.headers, Diagnostic.request, Diagnostic.response, Diagnostic.status, Diagnostic.duration, Diagnostic.searchable values.
  - [data-model.md](data-model.md) — Revision.team, Revision.visibility revision, Job intent.mutation, Job intent.effect, Job intent.target, Job intent.expected generation, Job intent.retry state, Job intent.due time.

- [X] T004 [P] Implement locked enable/disable, provider change and token issuance/rotation in server/commands/directoryConnectionUpdate.ts. Follow the management contract for generation, verifier-only storage, overlap, revocation, no-op retries and human audit attribution. Disable atomically releases links/mappings and bumps visibility while preserving accounts, groups, suspension and handover.
- [X] T005 [P] Implement direct TeamDomain scope resolution, ordered team/user locks, post-lock scope and old-email recheck, conflict retry and local counterpart lookup in server/commands/directoryScope.ts. Coordinate competing domain changes in server/models/TeamDomain.ts; enforce mutation-time eligibility and verifier recheck under lock.
- [X] T006 [P] Implement transactional effect intents, deduplicated dispatch, nonfatal afterCommit wakeup and due-intent recovery in server/queues/tasks/DirectoryEffectTask.ts and server/queues/index.ts. Check generation and current target state before delivery. Register cron recovery and avoid queuing welcome secrets.
- [X] T007 Implement transactionally advanced team revisions in server/models/helpers/DirectoryRevisionHelper.ts and wire all visible user, group, membership and scope mutation paths including manual and bulk changes. Implement direct ID reads and snapshot list reads in server/routes/scim/queries.ts per provider contract, including bound equality grammar, local-first sibling lookup, stable root pagination, totals, projection and ephemeral Redis keys covering connection, current scope, revisions and normalized query.
- [X] T008 Mount the shared-host router in server/services/web.ts and server/routes/scim/index.ts. Add bounded streaming JSON parsing, both accepted media types, digest-based authentication, deployment and workspace gates, 50 requests/sec per bearer via Redis.ephemeralClient, Retry-After, safe SCIM errors and authenticated discovery including entries by ID per contracts/scim.md.
- [X] T009 Implement shared writable-resource normalization and ordered PATCH working-copy handling in server/routes/scim/normalize.ts and resource/list presentation in server/presenters/scim.ts. Cover all four provider dialects, replacement clearing, password omission, immutable groups on Users, extension roles and SCIM status, Location and meta fields.

**Checkpoint.** A fixture can enable a connection, issue a bearer and exercise authenticated discovery. All story phases depend on this foundation.

## Phase 3 — US1 · Offboard a leaver across workspaces (P1, MVP)

**Goal and independent test.** Seed connected and directly overlapping workspaces plus a transitive control. Deactivate a matching editor, repeat with DELETE and check original time, provider, content and disconnection within 60 seconds. Transfer one credential and advance to day 14 with cleanup paused to check the other expires.

- [X] T010 [P] [US1] Cover SCIM lifecycle and interactive access acceptance in server/routes/scim/offboarding.test.ts, including three eligible teams, unrelated IDs, duplicate deactivation, independent admin suspension, last-admin rollback and missed disconnect signals.
- [X] T011 [P] [US1] Cover API key, OAuth access/refresh, expiry and transfer RPC contracts in server/commands/directoryHandover.test.ts with separate transactions, controlled time, daily inventory and replay.
- [X] T012 [US1] Implement atomic scope-wide suspend/reactivate in server/commands/directoryLifecycle.ts. Preserve content and groups, record episode, snapshot live credentials, rotate session and welcome versions, emit attributed users.suspend events, revisions and post-commit intents including fresh welcome on reactivation. Wire active changes and DELETE via server/routes/scim/users.ts; use the shared command for JumpCloud PUT.
- [X] T013 [P] [US1] Publish committed disconnects across nodes and revalidate active identities at least every 60 seconds in server/services/websockets.ts and server/collaboration/SessionExtension.ts. Keep new interactive sessions and editor writes gated on active state.
- [X] T014 [P] [US1] Enforce episode-specific grace and exact deadline in server/middlewares/authentication.ts, server/utils/oauth/OAuthInterface.ts and server/queues/processors/UserSuspendedProcessor.ts including demotion cleanup. Serialize refresh by stable grant ID with transfer/expiry; retain ordinary suspension behavior.
- [X] T015 [US1] Implement authenticated admin inventory and reassignment RPCs in server/routes/api/directorySync/handover.ts and server/commands/directoryHandover.ts; validate live item, actor, credential and active local recipient under lock, derive new-owner rights within credential limits and register routes in server/routes/api/index.ts.
- [X] T016 [US1] Schedule per-team daily admin reminders and idempotent expiry cleanup in server/queues/tasks/DirectoryHandoverTask.ts and server/emails/templates/DirectoryHandoverEmail.tsx. Link each item to an authenticated confirmation form in app/scenes/Settings/DirectoryHandover.tsx and register it in app/routes/settings.tsx; transfer only on confirmed POST.
- [X] T017 [US1] Present suspension provider and original time via server/presenters/user.ts and app/scenes/Settings/Users.tsx. Verify the MVP from provider deactivation through reminder, transfer and expiry using a fixture-issued bearer.

## Phase 4 — US2 · Prepare a joiner before first sign-in (P1)

**Goal and independent test.** Provision one new OneLogin user and link an existing mixed-case SSO address. Grant collection access through a pushed group. Open the welcome link on two devices in an SSO-only team, then link SSO and verify the same account and access. Change email, suspend and reactivate to verify fresh delivery and invalidation.

- [X] T018 [P] [US2] Exercise Users/Groups CRUD, discovery/list semantics, sibling isolation, atomic conflicts, provider dialects, immediate cached reads and 1,000-member replay/rollback in server/routes/scim/resources.test.ts against PostgreSQL and Redis.
- [X] T019 [P] [US2] Exercise reusable welcome redemption, SSO linkage, changed-email delivery and stale/expired/suspended links in server/routes/auth/directoryWelcome.test.ts, including two independent browser sessions.
- [X] T020 [US2] Implement create/link and profile PUT/PATCH in server/commands/directoryPersonUpdate.ts and complete server/routes/scim/users.ts. Match locally by exact folded email, enforce external ID uniqueness and userName agreement; use pre-change scope for profile fanout and local-only role/external ID. Apply effective role (explicit, highest mapped, default), name, title and photo rules; commit lifecycle, audit, revisions and generation-checked notification/avatar intents atomically.
- [X] T021 [US2] Implement local Groups CRUD and read-only user membership projection in server/routes/scim/groups.ts and server/commands/directoryGroupUpdate.ts. Resolve all member IDs before any write, enforce size/name bounds, deduplicate deltas, preserve group UUID, update effective roles and collection access immediately, and delete with per-item contextual events.
- [X] T022 [US2] Protect managed fields, roles and groups in server/routes/api/users/users.ts, server/routes/api/groups/groups.ts and all equivalent self-service and user-centric commands. Guard both existing-user branches of server/commands/userProvisioner.ts and exclude directory groups from server/commands/groupsSyncer.ts so verified SSO links without overwriting assignments.
- [X] T023 [US2] Implement seven-day version-bound redemption in server/routes/auth/directoryWelcome.ts, mount in server/routes/auth/index.ts and filter credential URLs from logs. Recheck active team/user/address/version, sign in to workspace home with no-store and no-referrer. Implement usual-sender welcome, reactivation and new-address sign-in messages in server/emails/templates/DirectoryWelcomeEmail.tsx via T006, including the specified change subject and post-commit SSO-style photo import.
- [X] T024 [US2] Expose title and management state through server/presenters/user.ts and group presentation; render title on the member profile and provider-labelled read-only fields in app/scenes/Settings/Users.tsx. Disable all managed rename and membership controls including app/scenes/Settings/GroupMembers.tsx and alternate member actions.

## Phase 5 — US3 · Delegate connection and role management (P1)

**Goal and independent test.** As admin enable sync and grant a member access. As delegate connect a provider, observe a test within one second, rotate, remove the higher of two mappings and check roles within one minute. Revoke the grant in another session and check the next management request fails.

- [X] T025 [P] [US3] Test management RPC authorization, rollout/off transitions, provider changes, rotation overlap and immediate revocation in server/routes/api/directorySync/management.test.ts; cover scoped access to info, roles and admin-only grants.
- [X] T026 [P] [US3] Test explicit overrides, ranking, defaults, generation races, last-admin safety and reconciliation deadline in server/commands/directoryRoles.test.ts.
- [X] T027 [US3] Implement active APP-session abilities in server/policies/directorySync.ts and register validated setEnabled, setManager, info, setProvider and rotateToken RPCs in server/routes/api/directorySync/management.ts. Use current team state on every call, T004 for token transitions and no-store for plaintext issuance. Return local counts, last request and 24-hour errors; update overview counters and send an authorized team refresh signal within one second of the provider test.
- [X] T028 [US3] Implement roles/updateRoles in server/routes/api/directorySync/roles.ts and bounded retryable reconciliation in server/queues/tasks/DirectoryRolesTask.ts. Validate local groups and supported roles, prevent last-admin loss before accepting, atomically replace mappings/default, audit operator and enqueue generation. Serialize with incoming writes and measure oldest pending age.
- [X] T029 [US3] Add admin toggle in app/scenes/Settings/Authentication.tsx and member grant control in app/scenes/Settings/Users.tsx. Wire lazy, policy-gated Directory sync settings through app/routes/settings.tsx and app/hooks/useSettingsConfig.ts using app/stores/DirectorySyncStore.ts for authorized info refresh and role state.
- [X] T030 [US3] Build responsive Overview, Roles and four provider-specific setup guides in app/scenes/Settings/DirectorySync.tsx. Include keyboard-accessible URL/token copy, one-time secret held only in component memory until dismissal, live test feedback and default/mapping editors.

## Phase 6 — US4 · Diagnose a failed sync (P2)

**Goal and independent test.** Submit successes and failures with nested attributes to two teams. Filter one team by error class and identity, inspect detail and compare every exported record across pages. Verify secret masking, workspace isolation, grant revocation and day-30 expiry.

- [X] T031 [P] [US4] Test list/detail/export contract against two teams and a revoked delegate in server/routes/api/directorySync/logs.test.ts, including multi-page export, snapshot consistency, combined filters and expired rows.
- [X] T032 [P] [US4] Test full-router capture in server/routes/scim/diagnostics.test.ts including malformed input, missing auth, rate limits, nested credentials and PATCH path/value secrets, queue failures and response completion independent of persistence.
- [X] T033 [US4] Wrap the entire SCIM router in server/routes/scim/diagnostics.ts. Capture bounded exchanges, sanitize path/query/headers/bodies before dispatch using server/logging/sanitize.ts classifications, preserve unexpected non-secret shapes and extract searchable nested values. Emit one operational record even for unattributable failures; emit provider/status volume, latency, suspension timing and cache metrics without identity labels.
- [X] T034 [US4] Persist sanitized attributed exchanges asynchronously after response by request UUID and schedule 30-day retention in server/queues/tasks/DirectoryDiagnosticTask.ts. Observe failed dispatch/persistence and avoid double-counting T027 overview signals.
- [X] T035 [US4] Implement authorized logs/log/exportLogs in server/routes/api/directorySync/logs.ts with one sanitized presenter in server/presenters/directoryDiagnostic.ts. Scope and filter before cursor paging, exclude expired entries and stream all matching JSON from a consistent snapshot using the same record shape.
- [X] T036 [US4] Connect keyboard-accessible log filters, cursor navigation, safe text detail and authenticated filtered download in app/scenes/Settings/DirectorySyncLogs.tsx and mount in app/scenes/Settings/DirectorySync.tsx.

## Phase 7 — Polish and release validation

- [X] T037 [P] Run the browser/mail, cross-node, migration, worker-retry and focused regression checks in specs/001-directory-sync/quickstart.md, plus Yarn type, lint and formatting checks. Record outcomes against the release candidate.
- [ ] T038 [P] Execute the load and provider suite scenarios in specs/001-directory-sync/quickstart.md. Check the 9,000-user Entra cycle, unique Okta pages, sibling cache freshness, atomic group limit and suspension latency budgets. Validate all four presets without custom mappings.
- [ ] T039 Verify the pilot, freeze and GA rollout gates in specs/001-directory-sync/plan.md against server/utils/directorySyncEligibility.ts. Confirm cohort IDs with release operations before activation. Track eligible connected share at GA+90 days and quarterly offboarding ticket reduction against SC-001 and SC-003.

## Dependencies and parallel execution

Setup → foundation → US1 → US2 → US3 → US4 → release validation is the incremental delivery order. T004–T006 can proceed together after T003. US1 provides the lifecycle command and handover that US2 invokes. US3 consumes US2’s effective-role and ownership rules. US4’s capture can start against the foundation, but completing its export and UI requires US3 policy and settings. Coordinate shared router and settings registrations sequentially.

| Story | Parallel example |
| --- | --- |
| US1 | Write T010 and T011 together. After T012, build socket enforcement (T013) alongside credential grace (T014). |
| US2 | Write resource protocol scenarios (T018) alongside welcome/SSO scenarios (T019). |
| US3 | Write delegated RPC cases (T025) alongside role reconciliation cases (T026). |
| US4 | Write scoped export cases (T031) alongside sanitized capture cases (T032). |

## Implementation strategy

Deliver phases 1–3 as the offboarding MVP using seeded accounts and connection configuration. Validate each subsequent phase with its independent test before expanding rollout. Complete both release validation tracks before the GA eligibility change.
