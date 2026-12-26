# Tasks: Directory Sync

Based on [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [SCIM](contracts/scim.md), [management](contracts/management.md) and [quickstart](quickstart.md).

Paths are repository-relative. [P] marks independent work within a ready batch. Write the listed acceptance tests first and run each story’s focused suites before advancing. For descriptive fields the citations use the table’s wording. Generate migrations with Yarn Sequelize CLI and substitute the generated timestamp for TIMESTAMP.

## Phase 1: Setup

- [X] T001 Prepare isolated development and test databases, Redis, captured SMTP and TLS per specs/001-directory-sync/quickstart.md and verify the supported Node and immutable Yarn install against package.json.
- [X] T002 [P] Define provider presets, role extension, SCIM envelopes and typed settings DTOs without stored secrets in shared/types/directorySync.ts from both contracts.
- [X] T003 [P] Add self-hosted SCIM_ENABLED handling in server/env.ts and implement trusted pilot ID and entitlement resolution with UTC rollout boundaries and missing-data denial in server/utils/directorySyncAvailability.ts per research.md.

## Phase 2: Foundational prerequisites

Complete before any story. Establish reusable persistence, diagnostics and transaction boundaries.

- [X] T004 Inspect live email uniqueness and duplicates, then generate server/migrations/TIMESTAMP-directory-core.js for core models T005–T006, UUID references, timestamps, domain and reverse membership indexes and any missing live email constraint. Abort safely on duplicates.
- [X] T005 [P] Implement connection, rotation and delegation persistence in server/models/DirectoryConnection.ts, server/models/DirectoryToken.ts and server/models/DirectoryManager.ts per data-model.md `DirectoryConnection.teamId`, `DirectoryConnection.creatorId`, `DirectoryConnection.provider`, `DirectoryConnection.enabled`, `DirectoryConnection.epoch`, `DirectoryConnection.defaultRole`, `DirectoryConnection.rulesVersion`, `DirectoryConnection.appliedVersion`, `DirectoryConnection.lastRequestAt` `DirectoryToken.connectionId`, `DirectoryToken.digest`, `DirectoryToken.slot`, `DirectoryToken.issuedAt`, `DirectoryToken.expiresAt`, `DirectoryToken.actorId` `DirectoryManager.teamId`, `DirectoryManager.userId`, `DirectoryManager.grantedById`. Keep credentials out of projections.
- [X] T006 [P] Implement indexed request storage in server/models/DirectoryExchange.ts per data-model.md `DirectoryExchange.teamId`, `DirectoryExchange.connectionId`, `DirectoryExchange.receivedAt`, `DirectoryExchange.method`, `DirectoryExchange.path`, `DirectoryExchange.query`, `DirectoryExchange.status`, `DirectoryExchange.durationMs`, `DirectoryExchange.resource`, `DirectoryExchange.headers`, `DirectoryExchange.request JSON`, `DirectoryExchange.response JSON`, `DirectoryExchange.email`, `DirectoryExchange.externalId`.
- [X] T007 [P] Implement recursive redaction before storage or logging in server/utils/directoryRedaction.ts for malformed bodies, serialized values, URLs, embedded secrets, passwords, cookies, links and authorization headers while retaining unexpected safe fields.
- [X] T008 Register core models in server/models/index.ts and implement ordered serializable team and target locks, scoped NO_KEY_UPDATE, parent checks, epoch revalidation, last-admin protection and bounded race retries in server/commands/directoryTransaction.ts.
- [X] T009 Implement bounded original input capture and once-only finish/close handling in server/routes/scim/exchange.ts. Sanitize before extracting search values, immediately persist attributable exchanges, update last activity, signal refresh and count failures. Emit safe operational metadata even for anonymous failures.
- [X] T010 Add contextual SCIM actor, source and connection attribution for user/group events and human attribution for settings changes in server/models/Event.ts and server/presenters/event.ts. Verify core migrations on both disposable databases per specs/001-directory-sync/quickstart.md.

## Phase 3: US1 — Delegate setup to IT (P1, MVP)

Goal: let IT connect without unrelated privileges. Independently enable, delegate, probe, rotate twice, advance one hour, revoke on an open page and disable. Verify denial, fresh setup and unchanged settings access.

### Acceptance tests

- [X] T011 [P] [US1] Cover rollout dates, self-hosted defaults, APP-only toggle/delegate/info/generate/test, cross-team denial, stale grants and concurrent disable in server/routes/api/directorySync/setup.test.ts.
- [X] T012 [P] [US1] Cover discovery representations, cookie rejection, rotation windows, repeated rotation, disable, request 51, limiter failure, media types and safe failures in server/routes/scim/discovery.test.ts.

### Implementation

- [X] T013 [P] [US1] Define availability, active local delegation and separate admin-only abilities in server/policies/directorySync.ts and expose them through server/policies/team.ts without expanding general permissions.
- [X] T014 [P] [US1] Implement locked toggle, delegation, token generation and rotation in server/commands/directoryConnection.ts per contracts/scim.md. Fence old work on disable, preserve obligations, recheck actor and provider, audit issuance and return plaintext once.
- [X] T015 [US1] Mount bearer-only /scim/v2 before browser routes in server/services/web.ts and server/routes/scim/index.ts. Wire T009, digest lookup, live eligibility, atomic Redis.ephemeralClient sliding window, Retry-After, bounded JSON parsing and SCIM errors including 413 and 503.
- [X] T016 [US1] Implement authenticated configuration, schema and resource type collections and individual discovery reads in server/routes/scim/discovery.ts. Cache immutable documents only.
- [X] T017 [US1] Register validated APP and CSRF-protected settings RPCs in server/routes/api/index.ts and server/routes/api/directorySync/index.ts. Implement setup operations from T011, no-store generation, latest authenticated probe and overview using server/presenters/directorySync.ts. Start managed counts at zero until link tables land.
- [X] T018 [US1] Add policy-driven lazy navigation in app/routes/settings.tsx and scoped state in app/stores/DirectorySyncStore.ts. Clear privileged data on denial and team switch.
- [X] T019 [P] [US1] Add admin toggle in app/scenes/Settings/Authentication.tsx and delegation with copied-token rotation warning in app/scenes/Settings/Users.tsx.
- [X] T020 [P] [US1] Build accessible Overview in app/scenes/Settings/DirectorySync.tsx with counts, activity, rolling errors, all five guides and presets, badges, separate copy controls, secret dismissal, rotation and provider probe feedback per management contract.

## Phase 4: US2 — Prepare a joiner before first sign-in (P1)

Goal: provision one usable identity. Independently race assignments, link an existing SSO account, open home twice on distinct devices, link SSO and change address. Verify identity, content, mail counts and old link invalidation.

### Acceptance tests

- [X] T021 [P] [US2] Cover Users list, filters, projection, POST replay, GET/PUT/PATCH, provider variants, direct versus transitive matches, remote restrictions, collisions and rollback without effects in server/routes/scim/users.test.ts.
- [X] T022 [P] [US2] Cover reusable links, recipient changes, expiry, SSO-only home and assigned content in server/routes/auth/directory.test.ts and preserved linking and managed values in server/commands/userProvisioner.test.ts.

### Implementation

- [X] T023 [US2] Generate server/migrations/TIMESTAMP-directory-users.js and register server/models/DirectoryUser.ts, server/models/DirectoryEffect.ts and profile fields in server/models/User.ts per data-model.md `DirectoryUser.userId`, `DirectoryUser.teamId`, `DirectoryUser.connectionId`, `DirectoryUser.externalId`, `DirectoryUser.explicitRole`, `DirectoryUser.link epoch` `User.title`, `User.avatar revision`, `User.link generation`, `User.name`, `User.email` `DirectoryEffect.mutation ID`, `DirectoryEffect.subject`, `DirectoryEffect.effect kind`, `DirectoryEffect.revision`, `DirectoryEffect.epoch`, `DirectoryEffect.delivery state`, `DirectoryEffect.retry time`. Wire live people counts in server/presenters/directorySync.ts.
- [X] T024 [P] [US2] Implement shared bound equality grammar, value-free shape caching, resource allowlists, UUID paging, totals and projection in server/routes/scim/query.ts per contracts/scim.md.
- [X] T025 [P] [US2] Implement merged identity validation, address mirroring, provider normalization, replacement clearing, ordered PatchOp, role extension and read-only attributes in server/routes/scim/userSchema.ts.
- [X] T026 [P] [US2] Implement purpose-bound recipient and generation checks, generic failure, suppressed logging, no-referrer/no-store and normal home session issuance in server/routes/auth/directory.ts and mount in server/routes/auth/index.ts.
- [X] T027 [US2] Implement local-first lookup, direct TeamDomain join, deterministic fallback, scoped individual IDs and pre-change matching in server/commands/directoryScope.ts. Recheck scope under T008 locks.
- [X] T028 [US2] Implement local create/link, profile propagation, explicit/default role, link generation changes and transactional effect deduplication in server/commands/directoryUser.ts. Preserve local assignments and SSO identity, reject conflicting external IDs and gate lifecycle transitions until US3.
- [X] T029 [US2] Wire Users reads and writes in server/routes/scim/users.ts and server/routes/scim/index.ts with primary reads, actual group edges, remote field omission, meta, Location and committed responses in server/presenters/scimUser.ts.
- [X] T030 [P] [US2] Build workspace welcome and address-change mail with contracted subject and Get started links in server/emails/templates/DirectoryWelcome.tsx and server/emails/templates/DirectoryEmailChanged.tsx.
- [X] T031 [P] [US2] Guard managed profile, email confirmation, role and login updates in server/models/User.ts and server/commands/userProvisioner.ts by current epoch. Expose title and restricted Members metadata in server/presenters/user.ts and render locks and title in app/scenes/Settings/Users.tsx and app/scenes/Settings/Profile.tsx.
- [X] T032 [US2] Dispatch T030 and bounded safe avatar imports in server/queues/tasks/DirectoryEffectTask.ts via nonfatal afterCommit scheduling in server/commands/directoryUser.ts and retry scans in server/services/cron.ts. Recheck revision, recipient, epoch and active state, suppress stale results and avoid welcomes for existing links.

## Phase 5: US3 — Offboard and restore a person (P1)

Goal: close interactive access and preserve bounded integration handover. Independently suspend A/B/C with D indirectly related, transfer one of two credentials and restore after day 14. Verify disconnects, expiry, fresh mail and current grants.

### Acceptance tests

- [X] T033 [P] [US3] Test DELETE, inactive PUT/PATCH, repeat, isolated installations, live disconnect fallback, independent blocks, restored membership and stale links in server/routes/scim/lifecycle.test.ts.
- [X] T034 [P] [US3] Test admin-only list/reassign/revoke, transfer races, scope ceilings, refresh, reminders, earlier revocation and exact cutoff through restore and disable in server/routes/api/directorySync/handovers.test.ts.

### Implementation

- [X] T035 [US3] Generate server/migrations/TIMESTAMP-directory-lifecycle.js and register server/models/DirectorySuspension.ts and server/models/DirectoryHandover.ts per data-model.md `DirectorySuspension.user`, `DirectorySuspension.source connection`, `DirectorySuspension.provider snapshot`, `DirectorySuspension.startedAt`, `DirectorySuspension.restoredAt`, `DirectorySuspension.independent suspension marker` `User.suspendedAt` `DirectoryHandover.suspensionId`, `DirectoryHandover.original user`, `DirectoryHandover.API key`, `DirectoryHandover.OAuth authorization`, `DirectoryHandover.original scopes`, `DirectoryHandover.grant ceiling`, `DirectoryHandover.deadline`, `DirectoryHandover.state`, `DirectoryHandover.recipientId`, `DirectoryHandover.transferredAt`. Persist lineage ceilings and pending indexes.
- [X] T036 [US3] Implement atomic suspension, one-time credential capture, secret rotation, link invalidation, contextual events and source-specific restore with fresh welcome in server/commands/directoryLifecycle.ts. Integrate active transitions in server/commands/directoryUser.ts and local DELETE in server/routes/scim/users.ts. Preserve documents, memberships and independent causes.
- [X] T037 [P] [US3] Enforce interactive denial on session issuance and reconnect in server/middlewares/authentication.ts and add event-driven disconnect and 30-second fallback revalidation in server/queues/processors/WebsocketsProcessor.ts, server/queues/processors/CollaborationAuthorizationProcessor.ts and server/collaboration/SessionExtension.ts.
- [X] T038 [P] [US3] Lock items with credentials for transfer, revoke and expiry in server/commands/directoryHandover.ts. Validate active local recipients, intersect live rights with original ceilings and reject unenforceable transfers or stale state.
- [X] T039 [US3] Enforce captured exceptions and time limits on API key, OAuth access and refresh in server/middlewares/authentication.ts and server/routes/oauth/index.ts. Preserve ceilings through refresh, block new grants and exempt only captured records in server/queues/processors/UserSuspendedProcessor.ts.
- [X] T040 [P] [US3] Add admin-only handover operations to server/routes/api/directorySync/index.ts and authenticated action controls in app/scenes/Settings/DirectorySync.tsx after disable too. Show suspension provider and time only in app/scenes/Settings/Users.tsx via server/presenters/user.ts.
- [X] T041 [P] [US3] Schedule expiry and daily outstanding summaries for current admins in server/services/cron.ts and server/queues/tasks/DirectoryHandoverTask.ts with navigation-only Reassign links in server/emails/templates/DirectoryHandover.tsx.

## Phase 6: US4 — Manage access through groups (P1)

Goal: immediately reflect pushed access. Independently push Guest and Admin groups, override and clear role, remove Admin, change mappings and delete a group. Verify immediate reads, one-minute convergence, local locks and preserved content.

### Acceptance tests

- [X] T042 [P] [US4] Test Groups contract, invalid 1,000-member rollback, replay, suspended edits, grant cleanup, read freshness and login guards in server/routes/scim/groups.test.ts and server/commands/groupsSyncer.test.ts.
- [X] T043 [P] [US4] Test precedence, invalid roles, last-admin safety, stale versions, disable during reconciliation, recovery and workspace isolation in server/routes/api/directorySync/roles.test.ts.

### Implementation

- [X] T044 [US4] Generate server/migrations/TIMESTAMP-directory-groups.js and register server/models/DirectoryGroup.ts and server/models/DirectoryRoleRule.ts per data-model.md `DirectoryGroup.groupId`, `DirectoryGroup.teamId`, `DirectoryGroup.connectionId`, `DirectoryGroup.externalId`, `DirectoryGroup.link epoch` `DirectoryRoleRule.connectionId`, `DirectoryRoleRule.external group ID`, `DirectoryRoleRule.UserRole` `Group.id`, `Group.name` `GroupUser.group`, `GroupUser.user` `GroupMembership.resource grants`. Wire group counts in server/presenters/directorySync.ts.
- [X] T045 [P] [US4] Implement scoped set-based effective roles from live edges, overrides and defaults in server/commands/directoryRoles.ts and integrate in server/commands/directoryUser.ts with contextual instance saves.
- [X] T046 [P] [US4] Validate display names, local IDs, deduplicated membership replacement and ordered member PATCH paths in server/routes/scim/groupSchema.ts.
- [X] T047 [US4] Implement atomic group CRUD in server/commands/directoryGroup.ts with full-set validation, contextual additions, per-instance edge and grant removals, rule cleanup, immediate affected-role updates and policy invalidation.
- [X] T048 [US4] Register Groups in server/routes/scim/index.ts and implement local list, item and mutation responses in server/routes/scim/groups.ts using T024 and server/presenters/scimGroup.ts.
- [X] T049 [P] [US4] Guard local and login edits in server/commands/groupsSyncer.ts and server/routes/api/groups/groups.ts and lock pushed controls in app/scenes/Settings/Groups.tsx and app/scenes/Settings/GroupMembers.tsx until ownership ends.
- [X] T050 [P] [US4] Implement versioned audited roles RPC in server/routes/api/directorySync/index.ts and Roles editor with stale conflict recovery in app/scenes/Settings/DirectorySync.tsx and app/stores/DirectorySyncStore.ts.
- [X] T051 [US4] Schedule immediate nonfatal post-commit reconciliation from T050 in server/queues/tasks/DirectoryRolesTask.ts and ten-second recovery in server/services/cron.ts. Batch live recomputation, fence epoch/version, mark completion only after all batches and alert before one minute.

## Phase 7: US5 — Diagnose a failed update (P2)

Goal: locate and share safe evidence. Independently mix successful and failed requests, find a probe within one second, combine filters and compare all pages to JSON. Verify denial on revocation and exclusion at day 30.

### Acceptance tests

- [X] T052 [P] [US5] Test bounded malformed and nested payloads, unexpected fields, embedded credentials, close/finish deduplication, probe timing and anonymous telemetry in server/routes/scim/exchange.test.ts.
- [X] T053 [P] [US5] Test logs/export parity, combined filters across decoded query, headers and PATCH, cursor ties, disable, revoked access and retention in server/routes/api/directorySync/logs.test.ts.

### Implementation

- [X] T054 [US5] Implement shared scoped AND predicates, exact external IDs, case-insensitive emails, status classes, age exclusion and descending cursor in server/models/DirectoryExchange.ts with identical sanitized details in server/presenters/directoryExchange.ts.
- [X] T055 [US5] Add validated logs and export RPCs in server/routes/api/directorySync/index.ts with fresh authorization and snapshot-consistent streamed JSON across all matches.
- [X] T056 [P] [US5] Implement refresh notifications, combined search, paged Log details and matching download in app/stores/DirectorySyncStore.ts and app/scenes/Settings/DirectorySync.tsx. Clear results on denial.
- [X] T057 [P] [US5] Schedule nightly batched purge including search data in server/queues/tasks/DirectoryRetentionTask.ts and server/services/cron.ts. Retain only operational counts.

## Phase 8: Polish and cross-cutting concerns

- [X] T058 [P] Instrument provider/status volume, latency percentiles, cache hits, logging failures and receipt-to-suspension timing without identity labels in server/routes/scim/exchange.ts and server/commands/directoryLifecycle.ts.
- [X] T059 [P] Review keyboard, responsive layouts, translated labels and policy visibility in app/scenes/Settings/DirectorySync.tsx and app/scenes/Settings/Users.tsx.
- [X] T060 Run focused Vitest suites, type checks, lint and migration checks from specs/001-directory-sync/quickstart.md. Verify lock behavior with separate transactions for competing writers, unrelated joins and foreign-key inserts in server/commands/directoryTransaction.test.ts.
- [ ] T061 Execute specs/001-directory-sync/quickstart.md load and acceptance matrix. Record 9,000 identities, 90 pages, 40-minute cycles, 25/s bursts, rate cutoff, SC-002 timings, mapping and probe deadlines, four provider validations and SC-006 outcomes in release evidence.
- [ ] T062 Gate rollout against specs/001-directory-sync/plan.md on trusted domain ownership, pilot IDs, entitlement feed and validation evidence. Rehearse readers/workers before writes and ingress rollback retaining deadlines and cleanup. Schedule SC-001 and SC-003 measurements against specs/001-directory-sync/spec.md with baseline cohorts and dates.

## Dependencies and execution order

Setup → Foundation → US1 → US2 → US3 → US4 → Polish. US1 → US5 → Polish. US5 can use discovery failures as fixtures. Integrate shared router, settings, presenter and cron edits sequentially. US4 follows lifecycle for suspended membership checks. Run each story’s tests before implementation and again at its checkpoint. Apply and verify each generated migration before using its models.

## Parallel examples

| Story | Independent batches after prerequisites |
| --- | --- |
| US1 | T011 + T012, then T013 + T014. After T018 run T019 + T020. |
| US2 | T021 + T022. After T023 run T024 + T025 + T026. After T029 run T030 + T031. |
| US3 | T033 + T034. After T036 run T037 + T038. After T039 run T040 + T041. |
| US4 | T042 + T043. After T044 run T045 + T046. After T048 run T049 + T050. |
| US5 | T052 + T053. After T055 run T056 + T057. |

## Implementation strategy

Demonstrate delegated connection and discovery after US1 as the MVP. Keep partial provisioning out of production until lifecycle and authorization checks pass. Add joiners, offboarding and groups in order. A separate diagnostics workstream can start after US1 using the shared capture layer. Repeat earlier acceptance checks after integration and gate release on Phase 8.
