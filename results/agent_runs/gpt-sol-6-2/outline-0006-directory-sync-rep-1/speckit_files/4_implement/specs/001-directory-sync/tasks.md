---
description: "Implementation checklist for Directory Sync (SCIM 2.0)"
---

# Tasks for Directory Sync (SCIM 2.0)

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [SCIM contract](contracts/scim.md), [management contract](contracts/management.md), and [quickstart](quickstart.md).

**Format** — Sequential task ID, optional `[P]` for independent work on separate files, and story label in story phases. Paths are repository-relative. Field citations use implementation names for fields described in prose in the corresponding data-model row.

## Phase 1 — Setup

- [X] T001 Prepare disposable PostgreSQL, Redis and mail capture using `docker-compose.yml`, `.env.development` and `.env.test`. Start the services listed in `specs/001-directory-sync/quickstart.md` and establish the existing migration and focused test baseline.

## Phase 2 — Foundational prerequisites

- [X] T002 [P] Define SCIM resource, error and provider preset types and shared role vocabulary in `shared/types/DirectorySync.ts` from both contracts.
- [X] T003 [P] Implement server-side eligibility in `server/utils/directorySyncEligibility.ts` and add the validated `SCIM_ENABLED` setting in `server/env.ts` and `.env.sample`. Use the host entitlement source and immutable staged workspace IDs. Cover self-hosted 1.16 defaults and staged versus GA cloud availability.
- [X] T004 Generate `server/migrations/20261209070000-add-directory-sync-foundation.js` with Sequelize CLI and implement `server/models/DirectoryConnection.ts`, `server/models/DirectoryCredential.ts` and `server/models/DirectoryManager.ts`. Implement the UUID, FK, uniqueness, required values, enums, defaults, lifecycle and timestamp definitions in [data-model.md](data-model.md) for `DirectoryConnection.id`, `DirectoryConnection.workspaceId`, `DirectoryConnection.enabled`, `DirectoryConnection.provider`, `DirectoryConnection.privilegeMode`, `DirectoryConnection.defaultRole`, `DirectoryConnection.mappingVersion`, `DirectoryConnection.createdAt`, `DirectoryConnection.updatedAt`, `DirectoryCredential.connectionId`, `DirectoryCredential.digest`, `DirectoryCredential.issuedById`, `DirectoryCredential.authorityClass`, `DirectoryCredential.issuedAt`, `DirectoryCredential.overlapExpiresAt`, `DirectoryCredential.revokedAt`, `DirectoryManager.workspaceId`, `DirectoryManager.userId`, `DirectoryManager.grantedById`, `DirectoryManager.createdAt` and `DirectoryManager.updatedAt`.
- [X] T005 [P] Implement stable team authorization locks, canonical email write guards, active-admin preflight and conflict retries in `server/commands/directoryWorkspaceLocks.ts`, `server/models/User.ts`, `server/commands/userProvisioner.ts` and `server/routes/api/users/users.ts`. Coordinate ordinary user writes, promotions, demotions, suspension and deletion with SCIM. Add the normalized team/email lookup index in `server/migrations/20261209070100-index-directory-email-lookup.js` and reject ambiguous matches.
- [X] T006 Implement connection lifecycle, authoritative bearer digest lookup, authority checks, enable/disable, rotation and grant/revoke internals in `server/commands/manageDirectoryConnection.ts` and `server/policies/directorySync.ts`. Enforce [data-model.md](data-model.md) invariants for `DirectoryConnection.enabled`, `DirectoryConnection.privilegeMode`, `DirectoryCredential.authorityClass`, `DirectoryCredential.overlapExpiresAt`, `DirectoryCredential.revokedAt` and `DirectoryManager.userId` under the shared lock. Cancel processing and propagation on disable, preserve state, require a new token after re-enable and revoke delegated credentials before escalation.
- [X] T007 [P] Implement bounded SCIM JSON, SCIM error envelopes, discovery metadata, projection and stable one-based paging, and the allowlisted equality filter grammar in `server/routes/scim/protocol.ts` and `server/routes/scim/discovery.ts`. Support count-only queries and advertise unsupported features per the contract.
- [X] T008 Mount the SCIM router ahead of browser CSRF and fallback in `server/routes/scim/index.ts`, `server/services/web.ts` and `server/main.ts`. Apply TLS in production, anonymous safety limits before auth and a shared Redis connection budget after auth with Retry-After. Provide an attributable request hook for diagnostics and use structured credential-free operational logging.
- [X] T009 Create the validated APP-authenticated management router in `server/routes/api/directorySync/index.ts` and `server/routes/api/directorySync/schema.ts`, registered through `server/routes/api/index.ts`. Wire the minimum admin setup operations for enablement and credential issuance using T006 so offboarding can be exercised independently.

## Phase 3 — User Story 1: Offboard a person across workspaces (P1)

**Goal** — End access across approved linked accounts while preserving content and directory membership.

**Independent test** — Deactivate a person with established browser, collaboration, API-key and OAuth access in two approved, associated workspaces and one unlinked workspace. Within 60 seconds all four channels close only in the approved set. Reactivation restores current memberships and leaves old credentials revoked.

- [X] T010 [P] [US1] Add SCIM and transactional offboarding acceptance cases in `server/routes/scim/scim.test.ts` and `server/commands/directoryProvisioner.test.ts` covering linked and unrelated workspaces, DELETE tombstones, retries, manual holds, unlinking, privilege restrictions and last-admin races.
- [X] T011 [P] [US1] Add access and concurrency cases in `server/collaboration/AuthenticationExtension.test.ts`, `server/middlewares/authentication.test.ts` and `server/utils/oauth/OAuthInterface.test.ts` for lost disconnects, old credentials, stale cleanup after reactivation and racing issuance.
- [X] T012 [US1] Implement identity, binding and association persistence in `server/models/DirectoryIdentity.ts`, `server/models/DirectoryAccountAssociation.ts`, `server/models/DirectoryIdentityBinding.ts` and `server/migrations/20261209070200-add-directory-identities.js`. Map the DirectoryIdentity and account association row in [data-model.md](data-model.md) to `DirectoryIdentity.id`, `DirectoryAccountAssociation.identityId`, `DirectoryAccountAssociation.workspaceId`, `DirectoryAccountAssociation.userId`, `DirectoryIdentityBinding.connectionId`, `DirectoryIdentityBinding.identityId`, `DirectoryIdentityBinding.externalId`, `DirectoryIdentityBinding.explicitRole`, `DirectoryIdentityBinding.active`, `DirectoryIdentityBinding.profileRevision` and `DirectoryIdentityBinding.deletedAt`. Enforce scoped uniqueness and explicit association integrity.
- [X] T013 [P] [US1] Add bilateral link and approval persistence in `server/models/DirectoryWorkspaceLink.ts` and `server/migrations/20261209070300-add-directory-workspace-links.js`. Implement [data-model.md](data-model.md) definitions for `DirectoryWorkspaceLink.sourceConnectionId`, `DirectoryWorkspaceLink.targetWorkspaceId`, `DirectoryWorkspaceLink.status`, `DirectoryWorkspaceLink.sourceApprovedById`, `DirectoryWorkspaceLink.sourceApprovedAt`, `DirectoryWorkspaceLink.targetApprovedById` and `DirectoryWorkspaceLink.targetApprovedAt`, with approval reset on revocation.
- [X] T014 [P] [US1] Persist suspension provenance and durable generation-keyed disconnect work in `server/models/DirectorySuspension.ts`, `server/models/DirectoryPendingWork.ts` and `server/migrations/20261209070400-add-directory-suspensions.js`. Implement [data-model.md](data-model.md) User suspension sources and Pending work and events definitions for `DirectorySuspension.userId`, `DirectorySuspension.connectionId`, `DirectorySuspension.identityId`, `DirectorySuspension.suspendedAt`, `User.manualSuspendedAt`, `User.suspendedAt`, `DirectoryPendingWork.generation` and `DirectoryPendingWork.kind`. Backfill independent suspension provenance and preserve the effective timestamp on repeated deactivation.
- [X] T015 [US1] Implement bilateral management RPC actions for link initiation, approval, revocation and source-proposed, target-confirmed account association in `server/routes/api/directorySync/links.ts` and `server/commands/manageDirectoryLinks.ts`. Recheck workspace, admin authority and association consistency under ordered locks.
- [X] T016 [US1] Implement local and linked lookup plus atomic active-state changes and local deletion tombstones in `server/commands/directoryProvisioner.ts` and `server/routes/scim/users.ts`. Accept linked IDs for eligible GET/PUT/PATCH, prefer local username matches, keep DELETE and ordinary reads local, revalidate all affected accounts and credential authority under lock, and enforce admin and source-specific suspension safeguards. Record transactional audits using [data-model.md](data-model.md) Pending work and events fields `Event.workspaceId`, `Event.connectionId` and `Event.actorId`.
- [X] T017 [US1] Apply authoritative browser and API-key enforcement and transactional API key, OAuth grant and pending-code revocation in `server/commands/revokeDirectoryAccess.ts`, `server/middlewares/authentication.ts`, `server/utils/authentication.ts`, `server/utils/oauth/OAuthInterface.ts` and `server/queues/processors/UserSuspendedProcessor.ts`. Rotate browser session secrets, serialize issuance against holds and fence stale cleanup so reactivation grants fresh access only.
- [X] T018 [US1] Deliver and recover generation-checked collaboration disconnects across nodes in `server/queues/processors/WebsocketsProcessor.ts`, `server/queues/processors/CollaborationAuthorizationProcessor.ts`, `server/queues/tasks/DirectoryDisconnectTask.ts` and `server/collaboration/AuthenticationExtension.ts`. Schedule after commit and add bounded periodic reauthorization for lost notifications.

## Phase 4 — User Story 2: Connect a directory and delegate operations (P1)

**Goal** — Let admins configure Directory Sync and delegate provider setup within workspace policy.

**Independent test** — Enable an eligible workspace, grant a member delegation, connect a provider, verify one-time display and shared token overlap, then revoke delegation and confirm billing and privileged mapping remain admin-only.

- [X] T019 [P] [US2] Add management contract scenarios in `server/routes/api/directorySync/directorySync.test.ts` for APP auth, eligibility tiers, delegated versus privileged authority, immediate revocation, one-hour overlap and disabling/re-enabling.
- [X] T020 [P] [US2] Add provider preset display and setup instructions for Okta, Entra ID, OneLogin and JumpCloud in `app/scenes/Settings/components/DirectoryProviderSetup.tsx`, including accessible copy actions and one-time credential display cleared on navigation.
- [X] T021 [US2] Expose the full connection info, update, rotateToken and updateManager RPCs in `server/routes/api/directorySync/directorySync.ts` and `server/presenters/directoryConnection.ts`. Supply permission flags and overview counts, last request and 24-hour errors through query helpers. Audit actions with the authenticated human actor and workspace. Integrate diagnostic metrics in T039.
- [X] T022 [US2] Add policy-aware Directory Sync navigation, settings, and grant/revoke controls in `app/scenes/Settings/Users.tsx`, `app/hooks/useSettingsConfig.ts`, `app/routes/settings.tsx`, `app/scenes/Settings/DirectorySync.tsx`, `app/scenes/Settings/Authentication.tsx`, `app/scenes/Settings/components/DirectoryManagerControl.tsx` and `app/stores/DirectorySyncStore.ts`. Wire provider selection, overview and credential actions. Use the shared link RPC for authorized admin link and association actions.

## Phase 5 — User Story 3: Prepare a new joiner and maintain their profile (P1)

**Goal** — Provision and maintain profiles and deliver single-use sign-in in SSO-only workspaces.

**Independent test** — Provision a new user and match a case-variant existing email. Push membership and verify role and access before sign-in with US4 integrated. Change the new user's email, reject the old link, and redeem the replacement once within seven days.

- [X] T023 [P] [US3] Extend `server/routes/scim/scim.test.ts` and `server/commands/directoryProvisioner.test.ts` for provider wire fixtures, lookup scope, committed projections, create replay, concurrent email collision rollback and first-SSO preservation.
- [X] T024 [P] [US3] Add callback and delivery acceptance cases in `server/routes/auth/directoryInvitation.test.ts` for tenant binding, SSO-only entry, concurrent redemption, expiry, suspension, supersession and admin resend.
- [X] T025 [US3] Add invitation and durable notification storage in `server/models/DirectoryInvitation.ts`, `server/models/DirectoryPendingNotification.ts` and `server/migrations/20261209070500-add-directory-invitations.js`. Implement [data-model.md](data-model.md) definitions for `DirectoryInvitation.digest`, `DirectoryInvitation.userId`, `DirectoryInvitation.workspaceId`, `DirectoryInvitation.recipientEmail`, `DirectoryInvitation.issuedAt`, `DirectoryInvitation.expiresAt`, `DirectoryInvitation.consumedAt`, `DirectoryInvitation.invalidatedAt`, `DirectoryInvitation.purpose`, `DirectoryInvitation.profileRevision`, `DirectoryPendingNotification.purpose`, `DirectoryPendingNotification.profileRevision` and `DirectoryPendingNotification.idempotencyKey`.
- [X] T026 [P] [US3] Implement ordered User PATCH and full replacement normalization in `server/routes/scim/normalizeUser.ts`. Handle Okta string booleans and discard passwords, Entra pathless operations, OneLogin untyped emails and JumpCloud deactivating replacements. Validate resolved email agreement and the Outline role extension.
- [X] T027 [US3] Complete create, case-insensitive local account adoption, reprovisioning, profile fan-out and read/list projection in `server/commands/directoryProvisioner.ts`, `server/routes/scim/users.ts` and `server/presenters/scimUser.ts`. Preserve canonical IDs and SSO, preflight all email and identity conflicts, return committed results with local roles and groups, and fence safe photo ingestion by profile revision in `server/queues/tasks/UploadUserAvatarTask.ts`.
- [X] T028 [US3] Implement transactional invitation issuance, invalidation and redemption in `server/commands/directoryInvitations.ts` and `server/routes/auth/directoryInvitation.ts`, mounted through `server/routes/auth/index.ts`. Reuse normal workspace session creation, require current account state and email, redact tokens from logs and referrers, and return generic failures. Integrate existing first-SSO linking in `server/commands/userProvisioner.ts`.
- [X] T029 [US3] Wire post-commit, revision-checked welcome, reactivation and email-change delivery with the workspace sender in `server/queues/tasks/SendDirectoryInvitationTask.ts` and `server/emails/templates/DirectoryInvitationEmail.tsx`. Expose admin resend in `server/routes/api/directorySync/invitations.ts` and `app/scenes/Settings/components/DirectoryInvitationControl.tsx`.
- [X] T030 [US3] Show title on Profile and provider-managed name/email/role in `app/scenes/Settings/Users.tsx`, and enforce managed-field checks at existing write entry points in `app/scenes/Settings/Profile.tsx`, `app/scenes/Settings/components/DirectoryManagedUserFields.tsx`, `server/presenters/user.ts` and `server/routes/api/users/users.ts`. Restore local editing when active ownership ends.

## Phase 6 — User Story 4: Manage group membership and roles from the directory (P2)

**Goal** — Apply complete workspace-local group and role changes with admin safeguards.

**Independent test** — Push overlapping mappings and an explicit role, check precedence and workspace locality, then edit mappings and verify one-minute convergence and managed-field protections. A batch with an invalid member leaves all memberships and roles unchanged.

- [X] T031 [P] [US4] Add Group contract, batch, managed edit and reconciliation cases in `server/routes/scim/groups.test.ts` and `server/commands/directoryRoles.test.ts`, including 1,000 membership changes, overlength names, foreign members, Guest restrictions, deletion and last-admin rollback.
- [X] T032 [P] [US4] Implement ownership and mapping storage in `server/models/DirectoryGroup.ts` and `server/migrations/20261209070600-add-directory-groups.js`. Enforce the DirectoryGroup and mapping row in [data-model.md](data-model.md) for `DirectoryGroup.connectionId`, `DirectoryGroup.groupId`, `DirectoryGroup.externalId`, `DirectoryGroup.mappingRole`, `DirectoryGroup.createdAt`, `DirectoryGroup.updatedAt`, `Group.name`, `GroupUser.groupId` and `GroupUser.userId`.
- [X] T033 [US4] Implement role precedence, privilege checks, final admin preflight and versioned durable mapping reconciliation in `server/commands/directoryRoles.ts`, `server/routes/api/directorySync/mappings.ts` and `server/queues/tasks/ReconcileDirectoryRolesTask.ts`. Implement [data-model.md](data-model.md) versions `DirectoryConnection.mappingVersion` and `DirectoryPendingWork.mappingVersion`. Apply current roles in successful User and Group writes, fence obsolete jobs and finish the accepted mapping within one minute.
- [X] T034 [US4] Implement Group list/read/create/replace/PATCH/delete and batched local diffs in `server/routes/scim/groups.ts`, `server/routes/scim/normalizeGroup.ts` and `server/commands/directoryGroups.ts`. Validate the entire batch before writes, preserve local members' accounts, use GroupUser hooks and per-item audit events, and reconcile roles inside the transaction before rendering committed state.
- [X] T035 [US4] Add mapping and fallback controls and block manual modification of owned groups and edges in `app/scenes/Settings/components/DirectoryRoleMappings.tsx`, `app/scenes/Settings/Groups.tsx`, `server/routes/api/groups/groups.ts` and `server/commands/groupsSyncer.ts`. Update Guest cleanup in `server/models/User.ts`. Keep directory edges across SSO updates, suspension and Guest cleanup while applying existing Guest access restrictions. Restore local editing when disabled.

## Phase 7 — User Story 5: Diagnose a failed provisioning request (P2)

**Goal** — Give directory operators redacted, scoped and exportable diagnostics.

**Independent test** — Send successes and attributable failures with nested secrets, then filter by status and email. The matching screen and export contain the same sanitized entries, with foreign and expired entries excluded.

- [X] T036 [P] [US5] Add log and export contract scenarios in `server/routes/api/directorySync/logs.test.ts` for scope, all filters, fixed watermark, order, expiry, redaction and one-second successful-test visibility.
- [X] T037 [P] [US5] Implement bounded capture and recursive SCIM-specific redaction in `server/routes/scim/diagnostics.ts` and `server/logging/sanitize.ts`. Strip credentials before queueing or logging, including query values, PATCH paths and values, and reflected error details. Mark omitted payloads and include attributable errors and rate limits.
- [X] T038 [US5] Implement indexed, sanitized log persistence and database-time retention in `server/models/DirectoryRequestLog.ts`, `server/migrations/20261209070700-add-directory-request-logs.js`, `server/queues/tasks/RecordDirectoryRequestTask.ts` and `server/queues/tasks/PruneDirectoryRequestLogsTask.ts`. Apply [data-model.md](data-model.md) definitions for `DirectoryRequestLog.id`, `DirectoryRequestLog.connectionId`, `DirectoryRequestLog.workspaceId`, `DirectoryRequestLog.provider`, `DirectoryRequestLog.timestamp`, `DirectoryRequestLog.method`, `DirectoryRequestLog.path`, `DirectoryRequestLog.query`, `DirectoryRequestLog.status`, `DirectoryRequestLog.duration`, `DirectoryRequestLog.requestHeaders`, `DirectoryRequestLog.requestBody`, `DirectoryRequestLog.responseBody` and `DirectoryRequestLog.searchValues`. Wire the priority capture path and schedule pruning through `server/services/cron.ts` without gating the provider response.
- [X] T039 [US5] Implement authorized list and streamed JSON export over one scoped filter and watermark in `server/routes/api/directorySync/logs.ts` and `server/presenters/directoryRequestLog.ts`. Add the overview query and connect it to `server/routes/api/directorySync/directorySync.ts` from T021.
- [X] T040 [US5] Implement diagnostics filtering, details, refresh and export in `app/scenes/Settings/components/DirectoryDiagnostics.tsx` and connect it to `app/scenes/Settings/DirectorySync.tsx` and `app/stores/DirectorySyncStore.ts`.

## Phase 8 — Polish and release verification

- [X] T041 Add credential-free request volume, provider/status, median and p99 latency and suspension timing in `server/routes/scim/index.ts` and `server/commands/directoryProvisioner.ts`. Track post-GA eligible-workspace adoption and offboarding-tagged support trends against SC-005 in `specs/001-directory-sync/quickstart.md`.
- [ ] T042 Run the focused suites, migrations, typecheck and lint and execute the provider sandbox, browser, cross-node race, retention and scale acceptance in `specs/001-directory-sync/quickstart.md`. Record outcomes for SC-001–SC-004, including 9,000 lookups in 40 minutes, 25 requests/sec bursts, 100-record pages and all supported providers before GA.

## Dependencies and execution order

Setup → Foundation → US1 → US3 → US4. US2 starts after Foundation and uses US1's link APIs for linked-account controls. US5 starts after Foundation and integrates its live overview with US2. US3's full pre-sign-in group and role acceptance runs again after US4. US2's full connection-test visibility acceptance runs again after US5. Release verification follows all five stories.

T004 and T005 both precede T006. T006 and T007 precede T008 and T009. Within each story, prepare its acceptance cases before the implementation they exercise. Write storage before dependent commands, commands before routes, and routes before final UI integration. Register each story's endpoints in the foundational routers as it lands.

### Parallel examples

| Story | Work that can proceed concurrently |
| --- | --- |
| US1 | T010 and T011 cover separate suites. After those cases are prepared, T012, T013 and T014 cover separate persistence workstreams. |
| US2 | T019 prepares API acceptance while T020 builds provider setup using the management contract. |
| US3 | T023 and T024 cover separate suites. After those cases are prepared, T025 and T026 cover storage and wire normalization independently. |
| US4 | T031 prepares acceptance while T032 builds storage from the canonical model. T033 and T034 integrate in that order. |
| US5 | T036 and T037 cover the API test contract and ingress redaction on separate files. T038 integrates the capture plumbing. |

## Implementation strategy

1. Deliver the foundation and US1 as the MVP. Demonstrate two approved, associated accounts and an unaffected unlinked account, using seeded accounts and existing directory memberships.
2. Add the full setup/delegation experience and onboarding. Integrate group and role management, then finish diagnostics and the live setup overview.
3. Run each story's acceptance independently against its stated prerequisites and complete the provider, latency and scale checks before GA.
