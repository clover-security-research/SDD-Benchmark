---
description: "Implementation checklist for Directory Sync (SCIM 2.0)"
---

# Tasks — Directory Sync (SCIM 2.0)

**Inputs** — [Specification](spec.md), [plan](plan.md), [data model](data-model.md), [research](research.md), [contracts](contracts/directory-sync.md), and [validation guide](quickstart.md).

**Format** — Each task has a sequential ID and repository-relative paths. [P] identifies tasks that can run alongside the alternatives listed under Parallel Execution. Story labels identify the acceptance increment.

**Verification** — Use the independent acceptance checks below and the quickstart. The specification explicitly calls for named provider validation before GA. Proposed filenames name implementation targets for this checklist.

## Phase 1 — Setup

- [X] T001 Establish the development baseline using `package.json`, `docker-compose.yml`, and `specs/001-scim-directory-sync/quickstart.md`. Prepare PostgreSQL, Redis, and test SMTP with Yarn and existing services. Use the repository-pinned toolchain and dependencies.

## Phase 2 — Foundation

- [X] T002 [P] Implement default-on self-host operator availability and staged Cloud flag and plan eligibility in `server/env.ts` and `shared/utils/PlanHelper.ts`. Use deployment configuration for the March and June 2027 targets and expose a reusable workspace eligibility check for transport, management and workers.
- [X] T003 [P] Add the Sequelize migration `server/migrations/20261209120000-create-directory-sync.js` and connection and delegation models in `server/models/DirectoryConnection.ts` and `server/models/DirectoryManager.ts`. Implement [data-model.md](data-model.md) fields DirectoryConnection.UUID, DirectoryConnection.team, DirectoryConnection.provider, DirectoryConnection.enabled, DirectoryConnection.defaultRole, DirectoryConnection.current verifier, DirectoryConnection.previous verifier, DirectoryConnection.previous expiry, DirectoryConnection.configuration revision, DirectoryConnection.grant generation, DirectoryManager.team, DirectoryManager.user, DirectoryManager.grantor and DirectoryManager.grantedAt with their keys and constraints.
- [X] T004 [P] Implement shared SCIM transport primitives in `server/routes/scim/protocol.ts` and `server/routes/scim/discovery.ts`. Enforce bounded accepted media types, response and error schemas, safe errors and capability discovery by collection and ID. Define canonical input handling for ordered atomic PATCH and reject invalid paths and unsupported filters.
- [X] T005 Add stable workspace-ordered locking and committed revision reads and increments in `server/commands/directorySync/locking.ts`, `server/models/DirectoryReadRevision.ts`, and `server/migrations/20261209120100-create-directory-infrastructure.js`, implementing [data-model.md](data-model.md) fields Directory read revision.workspace, Directory read revision.connection and Directory read revision.monotonic revision. Use the same workspace lock for local changes affecting final-admin checks.
- [X] T006 Add transactional deferred intent persistence and recovery in `server/models/DirectoryIntent.ts`, `server/queues/tasks/DrainDirectoryIntentsTask.ts`, `server/services/cron.ts`, and `server/migrations/20261209120100-create-directory-infrastructure.js`. Implement [data-model.md](data-model.md) fields Deferred intent.transition/job key, Deferred intent.action, Deferred intent.resource reference, Deferred intent.revision, Deferred intent.status and Deferred intent.retryAt. Wake after commit without failing committed writes, recover missed wakeups, bound retries and fence handlers by eligibility, generation and resource revision.

## Phase 3 — US1 Connect and delegate a directory (P1, MVP)

**Goal** — An admin enables an eligible connection and delegates scoped operations.

**Independent test** — Enable and delegate, select a preset, copy and use the SCIM URL and token, and see discovery in the log within one second. Verify the previous token expires after an hour, revoking delegation removes management access, and disabling sync immediately rejects both tokens while preserving account state.

- [X] T007 [P] [US1] Implement active-member delegation and directory-specific abilities in `server/policies/directorySync.ts` and `server/policies/index.ts`. Reserve enablement, delegation and participation for admins, check local membership on each call and keep unrelated admin abilities outside the grant.
- [X] T008 [P] [US1] Implement pre-handoff redaction and bounded asynchronous request capture in `server/logging/directorySync.ts` and `server/models/SyncLogEntry.ts` with migration `server/migrations/20261209120200-create-directory-sync-log.js`. Implement [data-model.md](data-model.md) fields SyncLogEntry.connection, SyncLogEntry.team, SyncLogEntry.request UUID, SyncLogEntry.timestamp, SyncLogEntry.method, SyncLogEntry.path, SyncLogEntry.query, SyncLogEntry.headers, SyncLogEntry.body, SyncLogEntry.status, SyncLogEntry.response body, SyncLogEntry.duration, SyncLogEntry.resource, SyncLogEntry.normalized email and SyncLogEntry.external ID. Apply header allowlisting and nested sensitive-key and known-secret redaction across every field, deduplicate persistence retries, and count unattributed requests only in operational telemetry. Suppress raw request and secret response capture through `server/logging/tracing.ts`.
- [X] T009 [P] [US1] Add provider setup guidance for Okta, Entra ID, JumpCloud, OneLogin and generic SCIM in `app/scenes/Settings/DirectorySyncSetup.tsx`. Explain the common URL, bearer token, supported configuration and connection test for each preset.
- [X] T010 [US1] Implement configuration, delegation and rotation commands in `server/commands/directorySync/configure.ts`. Use a public selector, random secret and constant-time verifier comparison. Return raw tokens once, keep only the immediate predecessor during overlap, and serialize disablement against accepted writes. Clear both slots, advance grant generation and read revisions, and release managed-field ownership until eligible reconnection.
- [X] T011 [US1] Mount `/scim/v2` in `server/services/web.ts` and `server/routes/scim/index.ts`. Gate discovery and resources by eligible workspace and token, throttle across token versions with ephemeral Redis and return 429 with Retry-After. Attribute and capture requests with safe operational metrics including provider status and duration.
- [X] T012 [US1] Add APP-authenticated info, configure, delegate, updateProvider, rotateToken and initial recent-log RPCs in `server/routes/api/directorySync/index.ts`, `server/routes/api/directorySync/schema.ts`, and `server/routes/api/index.ts`. Enforce the policy, return token slot metadata in info, summarize managed counts, latest request and 24-hour errors, enforce log cutoff and attribute rotation audits to actor and connection.
- [X] T013 [US1] Register Directory Sync and implement admin controls, preset selection, overview, token copy and recent connection diagnostics in `app/routes/settings.tsx`, `app/hooks/useSettingsConfig.ts`, `app/stores/DirectorySyncStore.ts` and `app/scenes/Settings/DirectorySync.tsx`. Show scoped controls according to server-provided abilities and keep the raw token in one-time UI state.

## Phase 4 — US2 Remove access when someone leaves (P1)

**Goal** — Suspend an unequivocally matched managed identity across consenting peers and revoke live access.

**Independent test** — Seed managed identities and memberships in two reciprocally approved workspaces and an unrelated third. Deactivate via SCIM with open web and socket sessions and API and OAuth credentials. Verify revocation within 60 seconds, retained content and memberships, untouched unrelated account, and fresh welcome on reactivation with old credentials still revoked.

- [X] T014 [P] [US2] Implement directory account persistence and normalized-email invariants in `server/models/DirectoryAccount.ts`, `server/models/User.ts` and `server/migrations/20261209120300-create-directory-accounts.js`. Preflight legacy duplicates, enforce case-insensitive uniqueness for all workspace users and implement [data-model.md](data-model.md) fields DirectoryAccount.user, DirectoryAccount.connection, DirectoryAccount.normalized email, DirectoryAccount.externalId, DirectoryAccount.explicitRole, DirectoryAccount.directorySuspendedAt, DirectoryAccount.ownership of suspension, DirectoryAccount.profile revision and DirectoryAccount.directory photo reference.
- [X] T015 [P] [US2] Implement pair approvals and linked identity persistence in `server/models/DirectoryParticipation.ts`, `server/models/DirectoryIdentityLink.ts` and `server/migrations/20261209120400-create-directory-participation.js`. Implement [data-model.md](data-model.md) fields Participation approval.source team, Participation approval.peer team, Participation approval.canonical domain, Participation approval.approving admin/time, Participation approval.verified TeamDomain reference, Participation approval.verification status/time, Linked identity.source connection/account, Linked identity.existing target user and Linked identity.matching domain provenance.
- [X] T016 [P] [US2] Implement grant persistence and issuance, shared by reactivation and later onboarding, in `server/models/DirectorySignInGrant.ts`, `server/migrations/20261209120500-create-directory-sign-in-grants.js`, `server/commands/directorySync/signInGrants.ts` and `server/emails/DirectoryWelcomeEmail.tsx`. Implement [data-model.md](data-model.md) fields Sign-in grant.random digest, Sign-in grant.user, Sign-in grant.connection/generation, Sign-in grant.email snapshot, Sign-in grant.kind, Sign-in grant.expiry, Sign-in grant.consumedAt and Sign-in grant.supersededAt. Enforce one current grant and schedule transition-keyed workspace mail after commit using the intent drain.
- [X] T017 [US2] Implement DNS TXT challenge and periodic proof refresh with fail-closed domain removal in `server/commands/directorySync/participation.ts`, `server/models/TeamDomain.ts` and `server/queues/tasks/VerifyDirectoryDomainsTask.ts`. Add the admin participation RPC and settings controls in `server/routes/api/directorySync/index.ts` and `app/scenes/Settings/DirectoryParticipation.tsx`, integrating in `app/scenes/Settings/DirectorySync.tsx`. Register proof refresh in `server/services/cron.ts` and advance read revisions with approval and eligibility changes.
- [X] T018 [US2] Resolve managed local accounts and authorized peer links under ordered locks in `server/commands/directorySync/resolveIdentity.ts`. Check reciprocal verified domain approvals, exact old email and ambiguity, reject contradictory claims, never create peer users, and support a usable alias for GET, PUT and PATCH and local-first userName lookup. Recheck approval, domain and address scope on every use.
- [X] T019 [US2] Implement deactivation and reactivation in `server/commands/directorySync/userLifecycle.ts` and `server/models/User.ts`. Preserve content and group assignments, retain independent manual suspension, apply deactivation even to the last admin, rotate session signing material, invalidate current grants and atomically delete API keys, OAuth authorizations and outstanding codes. Emit transactional directory-sourced audits and post-commit suspension events and issue reactivation mail once per transition.
- [X] T020 [US2] Make suspension authoritative for ongoing session validation and serialize credential creation and refresh with lifecycle changes in `server/utils/authentication.ts`, `server/models/ApiKey.ts`, `server/models/oauth/OAuthAuthentication.ts` and `server/models/oauth/OAuthAuthorizationCode.ts`. Enforce cross-instance eviction for collaboration and notification sockets through `server/queues/processors/CollaborationAuthorizationProcessor.ts` and `server/queues/processors/WebsocketsProcessor.ts`. Record deactivation timing in `server/logging/directorySync.ts`.
- [X] T021 [US2] Expose Users by-ID GET, PUT and PATCH lifecycle updates and local DELETE in `server/routes/scim/users.ts` and `server/routes/scim/index.ts`. Handle JumpCloud PUT state, translate active changes consistently, validate usable aliases and return committed state. Bind the grant to a CSRF-protected confirmation and normal session redirect in `server/routes/auth/directory.ts` and `server/routes/auth/index.ts`, with atomic single use, expiry, email and eligibility checks.

## Phase 5 — US3 Prepare an account before first sign-in (P1)

**Goal** — Create or link a user, apply initial directory access and enable pre-SSO sign-in.

**Independent test** — Seed a group mapping, push a user and group membership in an SSO-only workspace and redeem the welcome link into workspace home with collection access. Verify case-variant linking and later SSO use the same UUID, changed email invalidates older links, replacement goes to the current address and replay, expiry and suspension block redemption.

- [X] T022 [P] [US3] Implement provider-specific input normalization and canonical user presentation in `server/routes/scim/providerInput.ts` and `server/routes/scim/presentUsers.ts`. Accept Okta string booleans while discarding passwords, Entra pathless object PATCH and OneLogin untyped email fallback. Represent a primary work email matching userName and read-only group memberships.
- [X] T023 [P] [US3] Implement DirectoryGroup persistence and basic mapping storage in `server/models/DirectoryGroup.ts` and `server/migrations/20261209120600-create-directory-groups.js`. Implement [data-model.md](data-model.md) fields DirectoryGroup and mapping.connection, DirectoryGroup and mapping.Group, DirectoryGroup and mapping.externalId, DirectoryGroup and mapping.mappedRole, DirectoryGroup and mapping.name and DirectoryGroup and mapping.GroupUser. Reuse Group and GroupUser and enforce connected-workspace membership validation.
- [X] T024 [P] [US3] Add revision-fenced, bounded photo retrieval and application in `server/queues/tasks/ApplyDirectoryPhotoTask.ts`, reusing external URL protections and checking the current profile revision before applying.
- [X] T025 [US3] Implement transactional create, link and profile update in `server/commands/directorySync/provisionUser.ts` and `server/commands/userProvisioner.ts`. Resolve exact normalized local email and workspace-scoped externalId, reject conflicts atomically, resolve linked accounts by the old address before validating the new one across all affected workspaces, preserve existing SSO identity resolution, and enqueue deduplicated mail and photo intents after commit. Extend `server/emails/DirectoryWelcomeEmail.tsx` for the changed-address subject and invalidate old grants on address changes.
- [X] T026 [US3] Implement rate-limited replacement with a uniform response in `server/routes/auth/directory.ts` and `server/commands/directorySync/signInGrants.ts`. Send only to the current eligible active managed recipient and supersede existing grants.
- [X] T027 [US3] Implement basic role precedence and guarded membership mutation in `server/commands/directorySync/resolveRole.ts` and `server/commands/directorySync/updateGroup.ts`. Apply explicit role, highest mapped role and default synchronously; preserve suspended assignments and enforce the final-admin guard under the same lock as local role changes. Wire group create and membership push sufficient for the pre-SSO access scenario in `server/routes/scim/groups.ts`.
- [X] T028 [US3] Complete Users POST, list, profile PUT and PATCH integration in `server/routes/scim/users.ts`. Implement idempotent create, ordered atomic updates, equality filters, count and projection with stable paging, committed by-ID reads and directory-sourced audit attribution.

## Phase 6 — US4 Manage roles and groups from the directory (P2)

**Goal** — Keep directory-owned roles and memberships current and prevent conflicting local edits.

**Independent test** — Push a group diff of up to 1,000 members and verify an invalid change rolls back entirely. Use overlapping Admin and Guest mappings, add and remove an explicit role, change mappings/default and observe reevaluation within one minute. Verify final-admin errors, local edit locks and isolation from peer roles and groups.

- [X] T029 [P] [US4] Add mapping configuration, revision-fenced reevaluation and per-account last-admin errors in `server/commands/directorySync/updateMappings.ts` and `server/queues/tasks/ReevaluateDirectoryRolesTask.ts`. Use stable local group IDs, reject foreign groups, persist revision and schedule after commit. Recheck eligibility and relevant actor access, audit actor and connection and expose pending revision and affected accounts in `server/routes/api/directorySync/index.ts` and `app/scenes/Settings/DirectoryMappings.tsx`.
- [X] T030 [P] [US4] Enforce local managed-group rename and membership locks in `server/routes/api/groups/groups.ts`, `server/policies/group.ts` and `server/commands/groupsSyncer.ts`. Reflect ownership in `app/scenes/Settings/Groups.tsx` and `app/scenes/Settings/GroupMembers.tsx`.
- [X] T031 [US4] Implement managed user name, email and role restrictions throughout `server/routes/api/users/users.ts`, `server/commands/userProvisioner.ts` and `server/models/User.ts`. Use the shared lock for competing role changes and local suspension, honor directory disablement, and expose provider and suspension time through `server/presenters/user.ts` to member administration in `app/scenes/Settings/Users.tsx`.
- [X] T032 [US4] Complete Groups GET, list, PUT, PATCH and DELETE in `server/routes/scim/groups.ts` and `server/commands/directorySync/updateGroup.ts`. Implement display name validation and scoped filters including group externalId, stable paging and projection, ordered atomic membership diffs including filtered removal, deletion with role recomputation, and transactional directory-sourced audit events. Keep all group and role writes inside the connected workspace.

## Phase 7 — US5 Diagnose a failed provisioning request (P2)

**Goal** — Give delegates scoped, searchable and exportable diagnostics.

**Independent test** — Send a failed attributed request with searchable fields and nested secrets. Compare the filtered screen and JSON export, verify the redaction and confirm regular members are denied and entries older than 30 days are unavailable.

- [X] T033 [P] [US5] Implement batched retention purge and scheduling in `server/queues/tasks/CleanupDirectorySyncLogsTask.ts` and `server/services/cron.ts`. Monitor failures and use indexed expiration boundaries.
- [X] T034 [P] [US5] Implement diagnostic filters, paging, details and export controls in `app/scenes/Settings/DirectorySyncLogs.tsx`. Keep the filter state shared between screen and download, then integrate into `app/scenes/Settings/DirectorySync.tsx` after RPC integration.
- [X] T035 [US5] Implement a shared workspace-scoped indexed query in `server/models/SyncLogEntry.ts` and wire log and streaming JSON export RPCs in `server/routes/api/directorySync/index.ts` and `server/routes/api/directorySync/schema.ts`. Apply the same status, method, resource, email, external ID and retention filters, stable cursor pagination for the screen and the full filtered set for export. Require an active delegate or admin on both paths.

## Phase 8 — Cross-cutting validation and rollout

- [X] T036 Implement bounded Redis list caching in `server/routes/scim/listCache.ts`, `server/routes/scim/users.ts` and `server/routes/scim/groups.ts`. Authenticate before reuse, key canonical queries by committed source and applicable peer revisions, recheck revisions before publishing cached results, and record cache reuse without identity labels. Cover visible local and directory changes, peer profile updates, link/approval/domain removal and connection changes with transactional revision bumps. Keep by-ID reads directly on committed state.
- [X] T037 [P] Add rollout reporting for eligible workspace adoption within 90 days, offboarding tickets quarter over quarter and revocation latency percentiles using `server/logging/Metrics.ts` and the reporting instructions in `specs/001-scim-directory-sync/quickstart.md`. Measure median under five seconds and p99 under 60 seconds, with provider-level status and latency.
- [X] T038 Execute applicable local acceptance checks from `specs/001-scim-directory-sync/quickstart.md`, including migration checks, multiple transactions and processes, 9,000-user lookup and cache freshness, throttle, redaction and retention. Run targeted lint and format checks plus `yarn tsc`; verify independent story acceptance against `specs/001-scim-directory-sync/spec.md`.
- [ ] T039 Run each named provider's published validation suite where available and exercise create, lookup, update, group push, deactivate, reactivate and pre-SSO sign-in using `app/scenes/Settings/DirectorySyncSetup.tsx` and `specs/001-scim-directory-sync/quickstart.md`. Record sandbox results before GA.

T039 is pending live validation. Local protocol fixtures exercise the named presets. This environment has no provider test tenants or provider-reachable HTTPS instance. See the [validation results](quickstart.md#implementation-validation).

## Dependencies and execution order

Setup → Foundation → US1 → US2 → US3 → US4 → cross-cutting validation. US5 uses the capture and access controls from US1 and can proceed independently of US2–US4. Coordinate edits to shared settings and RPC files before integrating US5.

US2 seeds account and membership fixtures for its standalone check. It includes grant issuance and redemption because reactivation already needs fresh welcome mail. US3 adds normal provisioning, initial group application and role resolution. US4 adds manager-driven mapping edits and full group lifecycle support. Validate US1 through discovery before user and group routes are available.

Foundation availability, connection schema and protocol can proceed in parallel after setup. Add locking before wiring commands and persist intents before registering deferred handlers. Within a story implement models before dependent commands, commands before dependent routes, and connect the UI once the corresponding contracts are in place.

## Parallel execution

- **US1** — Develop delegation policy, diagnostic capture and provider guides together after Foundation. Integrate configuration, transport, settings RPCs and UI in dependency order.
- **US2** — Build account persistence, participation/link persistence and grant issuance in parallel after US1. Connect the DNS and identity resolver, then implement lifecycle and credential revocation before exposing it through SCIM.
- **US3** — Build provider normalization and presentation, group persistence and photo processing together after US2. Integrate provisioning and membership after their schemas are ready.
- **US4** — Implement deferred mapping controls and local group locks concurrently after US3. Coordinate common model and settings integration with the group lifecycle tasks.
- **US5** — Implement purge and the standalone log settings component in parallel. Connect the latter after query and export RPCs are complete.

## Implementation strategy

1. Complete setup, foundation and US1 for a delegated connection and credential-rotation MVP. Validate it with authenticated discovery and the recent log.
2. Add US2 and US3 for offboarding and pre-SSO access, then US4 for complete group and mapping management.
3. Integrate US5 after US1 whenever capacity allows. Validate the complete feature, including provider sandbox results, before GA.
