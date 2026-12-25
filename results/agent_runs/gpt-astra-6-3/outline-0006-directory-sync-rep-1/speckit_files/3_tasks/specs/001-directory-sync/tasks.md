# Tasks: Directory Sync

Use [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [SCIM](contracts/scim.md), [management](contracts/management.md) and [quickstart.md](quickstart.md). Paths start at repository root. [P] identifies independent work within the indicated batch. Use strict TypeScript and existing dependencies.

Field references below use model names User for “User additions” and DirectoryDelivery for “Directory delivery”. Camel case names identify descriptive fields in the table. Apply the cited definitions to both migrations and models.

## Phase 1 — Setup

Prepare a reproducible integration environment. Proceed when both databases migrate and the test server starts.

- [ ] T001 Prepare supported Node, Yarn, PostgreSQL, Redis, HTTPS, captured SMTP and test SSO per specs/001-directory-sync/quickstart.md and verify package.json engines.
- [ ] T002 [P] Define SCIM_ENABLED, pilot UUID inputs and cloud entitlement adapter configuration in server/env.ts and .env.sample without secrets.
- [ ] T003 [P] Define shared provider, role, ability and management response types from both contracts in shared/types.ts.

## Phase 2 — Foundational prerequisites

Block all stories until schema, eligibility and transport boundaries are ready. Generate timestamped files under server/migrations/ with yarn sequelize migration:create --name=directory-sync and implement the following records in dependency order.

- [ ] T004 Create additive keys, foreign keys, timestamps and indexes in server/migrations/<timestamp>-directory-sync.js for T005–T010 following data-model.md, preserving SSO rows and guarding downgrade against lost associations and pending deadlines.
- [ ] T005 [P] Implement workspace state in server/models/DirectoryConnection.ts per data-model.md DirectoryConnection.teamId, DirectoryConnection.enabled, DirectoryConnection.provider, DirectoryConnection.defaultRole, DirectoryConnection.rulesVersion, DirectoryConnection.appliedVersion, DirectoryConnection.lastRequestAt.
- [ ] T006 [P] Implement rotation storage in server/models/DirectoryToken.ts per data-model.md DirectoryToken.connectionId, DirectoryToken.digest, DirectoryToken.slot, DirectoryToken.expiresAt, DirectoryToken.createdById.
- [ ] T007 [P] Implement delegated grants in server/models/DirectoryManager.ts per data-model.md DirectoryManager.teamId, DirectoryManager.userId, DirectoryManager.grantedById, DirectoryManager.grantedAt.
- [ ] T008 [P] Implement directed consent in server/models/DirectoryApproval.ts per data-model.md DirectoryApproval.fromTeamId, DirectoryApproval.toTeamId, DirectoryApproval.approvingAdminId, DirectoryApproval.timestamp.
- [ ] T009 [P] Implement scoped history and expiry/search indexes in server/models/DirectoryExchange.ts per data-model.md DirectoryExchange.teamId, DirectoryExchange.connectionId, DirectoryExchange.provider, DirectoryExchange.receivedAt, DirectoryExchange.durationMs, DirectoryExchange.status, DirectoryExchange.method, DirectoryExchange.path, DirectoryExchange.query, DirectoryExchange.requestHeaders, DirectoryExchange.requestBody, DirectoryExchange.responseBody, DirectoryExchange.resource, DirectoryExchange.searchText.
- [ ] T010 [P] Implement durable deduplicated delivery and reminder keys in server/models/DirectoryDelivery.ts per data-model.md DirectoryDelivery.changeId, DirectoryDelivery.recipientId, DirectoryDelivery.kind, DirectoryDelivery.generation, DirectoryDelivery.state, DirectoryDelivery.retryAt.
- [ ] T011 Register models in server/models/index.ts, migrate development and test databases and add multi-team fixtures with shared domains, admins and grants in server/test/factories.ts.
- [ ] T012 Centralize FR-01 UTC pilot and GA boundaries, fail-closed cloud checks, self-host default and global override in server/policies/directorySync.ts for requests, workers and presented abilities. Keep deadline enforcement independent.
- [ ] T013 Build APP-only CSRF-protected validated RPC dispatch in server/routes/api/directorySync/index.ts and register in server/routes/api/index.ts with session-derived tenancy, live policies and contract error codes.
- [ ] T014 Mount /scim/v2 before fallback in server/services/web.ts and implement bounded streaming JSON parsing, original payload separation, RFC media types, safe errors and committed response rendering in server/routes/scim/index.ts. Require authorization before dispatch.

## Phase 3 — User Story 1 — Delegate setup — MVP (P1)

Let administrators delegate one workspace connection. Independently verify a member can configure and test it, see Log within one second and lose access immediately on revocation.

### Acceptance checks

- [ ] T015 [P] [US1] Cover rollout boundaries, APP permissions, admin isolation, consent, same-session withdrawal and simultaneous rotations in server/routes/api/directorySync/directorySync.test.ts.
- [ ] T016 [P] [US1] Cover discovery, invalid challenges, third issuance, 59/60-minute overlap, throttling, disable and fresh issuance in server/routes/scim/scim.test.ts.
- [ ] T017 [P] [US1] Exercise nested secrets, malformed bodies, unknown tenants and failed history writes in server/routes/scim/exchange.test.ts.

### Implementation

- [ ] T018 [US1] Implement live admin versus active local manager checks in server/policies/directorySync.ts and expose scoped capabilities in server/presenters/team.ts.
- [ ] T019 [US1] Serialize enablement, manager grants, approvals, preset selection and token rotation in server/commands/directoryConnection.ts. Generate contract tokens with Node crypto, retain only digests, audit real actors and revoke both slots on disable while preserving managed state.
- [ ] T020 [US1] Authenticate every provider request by indexed digest and live eligibility in server/routes/scim/authentication.ts. Add Bearer challenges and rolling 50/s per digest via Redis.ephemeralClient with Retry-After.
- [ ] T021 [P] [US1] Implement schema-version and projection keyed immutable discovery lists and details including role extension and accurate capabilities in server/routes/scim/discovery.ts.
- [ ] T022 [P] [US1] Implement recursive pre-storage and presentation masking of normalized secret keys, cookies, embedded tokens and sign-in links across query, headers and bodies in server/routes/scim/mask.ts.
- [ ] T023 [US1] Wrap ingress through final errors in server/routes/scim/exchange.ts and server/routes/scim/index.ts. Await independent sanitized history, mark unreadable input, isolate unknown tenants, update activity and alert without changing responses. Schedule indexed 30-day purge in server/queues/tasks/PurgeDirectoryExchangesTask.ts.
- [ ] T024 [US1] Implement setEnabled, setManager, setApproval, setProvider, no-store rotateToken, info, test and scoped recent log in server/routes/api/directorySync/index.ts. Run internal discovery through capture and return exchangeId. Exclude expired entries and compute activity and 24-hour errors.
- [ ] T025 [US1] Register app/stores/DirectorySyncStore.ts in app/stores/RootStore.ts for management calls, overview and ability refresh without retaining plaintext tokens.
- [ ] T026 [P] [US1] Add admin enable/disable confirmation and reciprocal approval controls in app/scenes/Settings/Authentication.tsx and warned delegation in app/menus/UserMenu.tsx explaining indirect Admin access.
- [ ] T027 [P] [US1] Expose an independently authorized route via app/hooks/useSettingsConfig.ts and app/scenes/Settings/DirectorySync.tsx with four provider guides plus Other, Overview, separate URL and transient token copy, rotation warning, Test and recent Log. Clear sensitive state on exit or revocation.

## Phase 4 — User Story 2 — Start work on day one (P1)

Provision people and deliver immediate access. Independently assign new and existing SSO users with email login off, open home on two devices and verify email change and seven-day expiry.

### Acceptance checks

- [ ] T028 [P] [US2] Cover Users filters, projections, paging, provider variants, sibling visibility and safe errors in server/routes/scim/users.test.ts.
- [ ] T029 [P] [US2] Race assignment against sign-in and approval withdrawal in server/commands/directorySync.test.ts. Reload all participants to verify rollback, preserved content, managed edits and one delivery.
- [ ] T030 [P] [US2] Verify fragment redemption, SSO continuity, current permissions, reuse, invalidation and delayed mail in server/routes/auth/directory.test.ts.

### Implementation

- [ ] T031 [US2] Generate server/migrations/<timestamp>-directory-people.js via CLI, register server/models/DirectoryPerson.ts in server/models/index.ts and extend server/models/User.ts with folded email index and generation invalidation on every email change or suspension per data-model.md DirectoryPerson.userId, DirectoryPerson.connectionId, DirectoryPerson.externalId, DirectoryPerson.explicitRole, User.title, User.directorySuspensionConnectionId, User.providerSnapshot, User.suspendedAt, User.signInGeneration.
- [ ] T032 [US2] Build shared primary-database equality parsing, invalidFilter, stable UUID paging including count zero, projection, ListResponse, meta and Location in server/routes/scim/resources.ts.
- [ ] T033 [US2] Implement local-first resolution and direct reciprocal approval plus current domain checks in server/commands/directoryIdentity.ts. Limit sibling fallback to userName before paging in Team UUID order and sibling IDs to individual GET/PUT/PATCH. Hide foreign memberships and normalize misses.
- [ ] T034 [US2] Share folded address assignment locks with server/commands/userProvisioner.ts in server/commands/directorySync.ts. Lock teams and accounts in UUID order, recheck consent, address, token and uniqueness, reject ambiguity and last-admin loss, bind locally and propagate only profile fields to pre-change matches atomically. Deduplicate replay and audit directory source.
- [ ] T035 [US2] Normalize all four provider payloads in server/routes/scim/users.ts including mirrored email, name precedence, ignored passwords, photo, ordered PatchOp and PUT clearing. Wire reads and active writes in server/routes/scim/index.ts with read-only groups, local override/default resolution, sibling role checks and person totals in server/routes/api/directorySync/index.ts.
- [ ] T036 [US2] Guard managed name, email and role across self, admin, bulk and sign-in paths in server/policies/user.ts, server/models/User.ts and server/commands/userProvisioner.ts while preserving verified linking, SAML and disabled editing.
- [ ] T037 [US2] Present title and restricted management metadata in server/presenters/user.ts and app/models/User.ts. Show title in app/scenes/Settings/Profile.tsx and provider badges only in app/scenes/Settings/components/UsersTable.tsx. Disable blocked member actions in app/menus/UserMenu.tsx.
- [ ] T038 [US2] Persist delivery intents with changes in server/commands/directorySync.ts and schedule non-fatally after commit. Implement retry scans, stale photo rejection and bounded SSO avatar import in server/queues/tasks/DirectoryDeliveryTask.ts.
- [ ] T039 [US2] Mint purpose-bound seven-day grants only after reloading recipient, generation and active status in server/emails/templates/DirectoryWelcomeEmail.tsx and server/emails/templates/DirectoryEmailChangedEmail.tsx. Use workspace sender, specified subject and new address. Suppress duplicate welcome on active linking.
- [ ] T040 [US2] Implement fragment stripping and same-origin rate-limited POST at /auth/directory in server/routes/auth/directory.ts and mount in server/services/web.ts. Verify signature, purpose, account, workspace, generation and absolute expiry before normal home session creation with generic failures.

## Phase 5 — User Story 3 — Offboard across workspaces (P1)

End personal access while preserving eligible integrations. Independently suspend A/B with C unrelated, check live cutoff within 60 seconds, transfer one grant, expire another at day 14 and reactivate.

### Acceptance checks

- [ ] T041 [P] [US3] Cover cross-node suspension, repeated inactive, manual suspension, retained content, failed broadcasts and explicit restoration in server/commands/directorySuspension.test.ts.
- [ ] T042 [P] [US3] Cover API and OAuth scope, issuance denial, natural expiry, revocation and paused workers at deadline in server/middlewares/authentication.test.ts.
- [ ] T043 [P] [US3] Race admin transfer against expiry and reactivation, check daily reminders, foreign owners and disabled access in server/routes/api/directorySync/handovers.test.ts.

### Implementation

- [ ] T044 [US3] Generate server/migrations/<timestamp>-directory-handover.js via CLI and register server/models/DirectoryHandover.ts in server/models/index.ts with immutable history and pending indexes per data-model.md DirectoryHandover.suspensionEventId, DirectoryHandover.teamId, DirectoryHandover.originalOwnerId, DirectoryHandover.apiKeyId, DirectoryHandover.oauthAuthenticationId, DirectoryHandover.deadline, DirectoryHandover.state, DirectoryHandover.newOwnerId, DirectoryHandover.resolvedAt, DirectoryHandover.credentialId, DirectoryHandover.kind.
- [ ] T045 [US3] Implement idempotent suspension and explicit directory-only restoration in server/commands/directorySuspension.ts. Lock credentials, snapshot eligible grants once, rotate sessions, preserve documents and memberships, enforce expiry before cancellation, recompute current access and enqueue fresh welcome.
- [ ] T046 [US3] Wire inactive creation, PUT/PATCH, unassignment and local DELETE with approved propagation into server/routes/scim/users.ts and server/commands/directorySync.ts. Emit contextual users.suspend and preserve last-admin protection.
- [ ] T047 [P] [US3] Preserve immutable source through server/queues/processors/UserSuspendedProcessor.ts, server/queues/processors/UserDemotedProcessor.ts and server/queues/tasks/CleanupDemotedUserTask.ts to protect pending grants without changing manual cleanup.
- [ ] T048 [P] [US3] Broadcast post-commit disconnects and periodically revalidate live clients across nodes within 60 seconds via server/queues/processors/WebsocketsProcessor.ts and server/queues/processors/CollaborationAuthorizationProcessor.ts.
- [ ] T049 [P] [US3] Block personal login and issuance while checking concrete pending credential, owner, workspace, scope, revocation and both expiries on every use in server/middlewares/authentication.ts, server/models/ApiKey.ts and server/models/OAuthAuthentication.ts.
- [ ] T050 [US3] Implement locked transfer, revoke and expiry transitions with cache invalidation in server/commands/directoryHandover.ts. Preserve scope, enforce new owner permissions and prevent grant collisions. Add admin-only handovers and reassign after disable in server/routes/api/directorySync/index.ts.
- [ ] T051 [US3] Schedule deadline sweep and daily UTC deduplicated pending lists in server/queues/tasks/DirectoryHandoverTask.ts with current admin checks and Reassign links in server/emails/templates/DirectoryHandoverEmail.tsx.
- [ ] T052 [US3] Expose restricted suspension source and time via server/presenters/user.ts and app/scenes/Settings/components/UsersTable.tsx. Implement admin pending list and active local owner selection in app/scenes/Settings/Users.tsx.

## Phase 6 — User Story 4 — Keep access aligned (P1)

Mirror groups and roles. Independently combine Guest and Admin groups, override with Viewer, clear to default and verify immediate collection changes and rule convergence within 60 seconds.

### Acceptance checks

- [ ] T053 [P] [US4] Cover Groups CRUD, filters, name limits, duplicate operations, foreign UUIDs and rollback at member 1,000 in server/routes/scim/groups.test.ts.
- [ ] T054 [P] [US4] Verify precedence, stale versions, failed scheduling, last admin, concurrent membership, restoration and unmanaged controls in server/commands/directoryRoles.test.ts.

### Implementation

- [ ] T055 [US4] Generate server/migrations/<timestamp>-directory-groups.js via CLI, preserve SSO uniqueness, differentiate generated IDs and register server/models/DirectoryMapping.ts in server/models/index.ts. Update server/models/ExternalGroup.ts per data-model.md ExternalGroup.directoryConnectionId, ExternalGroup.authenticationProviderId, ExternalGroup.externalId, ExternalGroup.groupId, DirectoryMapping.connectionId, DirectoryMapping.externalGroupId, DirectoryMapping.role.
- [ ] T056 [US4] Implement locked explicit → highest mapped → default evaluation in server/commands/directoryRoles.ts with promotions before demotions and last-admin checks. Reuse on override, assignment and restoration in server/commands/directorySync.ts and server/commands/directorySuspension.ts.
- [ ] T057 [US4] Apply validated final membership differences transactionally in server/commands/directoryGroup.ts using contextual GroupUser events, stable source identity and synchronous role updates. Delete only linked grants and mappings, audit changes and invalidate policies and collections after commit.
- [ ] T058 [US4] Mount directory-only Groups reads and writes in server/routes/scim/index.ts and server/routes/scim/groups.ts using shared resources, length errors, replay handling, PUT omission, filtered removals and ordered atomic patches up to 1,000 changes.
- [ ] T059 [US4] Block managed rename, deletion and membership changes while enabled in server/policies/group.ts, server/commands/groupsSyncer.ts and app/scenes/Settings/Groups.tsx including bulk and sign-in paths.
- [ ] T060 [US4] Add scoped mapping validation, group totals, rule reads and version-checked saveRoles with 409 and real actor audit in server/routes/api/directorySync/index.ts. Schedule reconciliation non-fatally after commit.
- [ ] T061 [P] [US4] Implement locked version batches, stale/disabled skips, retry scans until applied and lag alerts before 60 seconds in server/queues/tasks/DirectoryRolesTask.ts.
- [ ] T062 [P] [US4] Build Roles editor with default, mapping controls and stale refresh in app/scenes/Settings/DirectorySync.tsx and app/stores/DirectorySyncStore.ts.

## Phase 7 — User Story 5 — Diagnose a failed change (P2)

Let a delegate investigate failures. Independently combine Entra error class and email across pages and compare masked detail to complete JSON with another tenant seeded.

### Acceptance checks

- [ ] T063 [P] [US5] Verify literal combined filters, expired records, tenant isolation, snapshot consistency and export parity in server/routes/api/directorySync/log.test.ts.
- [ ] T064 [P] [US5] Compare storage and telemetry against received nested payloads, including unexpected harmless fields and embedded secrets in server/routes/scim/mask.test.ts.

### Implementation

- [ ] T065 [US5] Implement scoped retention-aware AND queries over status/class, method, resource and literal folded request text including path, headers, query and JSON in server/models/DirectoryExchange.ts. Re-mask contract fields and omit internal metadata in server/presenters/directoryExchange.ts.
- [ ] T066 [US5] Complete paginated log, entry and streamed export in server/routes/api/directorySync/index.ts using one descending receivedAt/id snapshot for all matching details and cleanup on disconnect.
- [ ] T067 [US5] Add combined filters, paging, masked detail and full filtered download in app/stores/DirectorySyncStore.ts and app/scenes/Settings/DirectorySync.tsx.
- [ ] T068 [US5] Instrument safe operator request fields, provider/status totals, latency distributions, discovery hits/misses and receipt-to-cutoff timing in server/routes/scim/exchange.ts and server/commands/directorySuspension.ts.

## Phase 8 — Polish and cross-cutting concerns

Require release evidence before rollout.

- [ ] T069 Run focused Vitest suites, yarn tsc and yarn lint per specs/001-directory-sync/quickstart.md. Verify migrations with legacy SSO rows, scoped NO_KEY_UPDATE contention and nonblocking foreign-key inserts in separate transactions.
- [ ] T070 Record four published provider suite outcomes, responsive keyboard-accessible delegate and two-device trials and disable/rollback rehearsal in specs/001-directory-sync/quickstart.md. Keep cutoff, handover and purge active during rollback.
- [ ] T071 Record 9,000-user lookup duration, 90 stable pages at 25/s bursts, throttle behavior and SC-02 latency percentiles against specs/001-directory-sync/plan.md in specs/001-directory-sync/quickstart.md.
- [ ] T072 Document launch measurement queries and review dates in specs/001-directory-sync/quickstart.md for SC-01 day-90 eligible cohort adoption and SC-03 quarter-over-quarter offboarding ticket reduction.

## Dependencies and execution order

Setup → Foundation → US1 → US2 → US3 → US4 → Polish. US1 → US5 → Polish. US5 can use seeded exchanges after US1. Merge shared RPC, store and settings changes serially in story order. US3 uses US2 identity and delivery. US4 integrates the US3 restoration path. Keep unsupported operations unavailable until their complete transaction and authorization paths land.

Within each story, establish failing acceptance cases first, implement in numbered order and rerun the focused suites with persisted state reloaded before advancing. Substitute each CLI-generated timestamp in migration paths and migrate development and test databases after each schema change.

## Parallel execution examples

After T001 run T002 with T003. After T004 distribute T005–T010, then register together.

| Story | Independent batches |
|---|---|
| US1 | T015–T017 together, T021 with T022 after T020, T026 with T027 after T025 |
| US2 | T028–T030 together using shared fixtures |
| US3 | T041–T043 together, T047–T049 together after T046 |
| US4 | T053 with T054, T061 with T062 after T060 |
| US5 | T063 with T064 using seeded exchanges |

## Implementation strategy

Demonstrate the US1 MVP through T027 with delegated discovery and rotation. Add onboarding, departure and group access in separate increments, then complete support diagnostics. Use existing collection access for the US2 trial and repeat with pushed groups after US4. Keep rollout gated until the complete quickstart passes. Schedule post-launch measurements separately from pre-launch evidence.
