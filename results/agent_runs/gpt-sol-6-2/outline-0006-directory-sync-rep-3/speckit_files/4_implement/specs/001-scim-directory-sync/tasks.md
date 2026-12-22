---
description: "Dependency-ordered implementation tasks for Directory Sync"
---

# Tasks for Directory Sync (SCIM 2.0 provisioning)

Use the feature specification, plan, research, data model, contracts and quickstart in `specs/001-scim-directory-sync/`. Paths to implementation files are repository-relative. Design references are relative to this feature directory. [P] marks tasks that can run concurrently within the phase.

## Phase 1 — Setup
- [X] T001 Prepare the disposable PostgreSQL, Redis and SMTP environment from `quickstart.md`, `.env.sample` and `package.json` and inspect historical case-insensitive duplicate accounts before selecting the migration/index strategy in `server/migrations/20261209000000-directory-sync.js`.



## Phase 2 — Foundational
- [X] T002 Implement additive connection, credential, grant and request-log storage and scoped indexes in `server/migrations/20261209000000-directory-sync.js` and register the corresponding models in `server/models/index.ts`. Apply [data-model.md](data-model.md) to `DirectoryConnection.id`, `DirectoryConnection.teamId`, `DirectoryConnection.provider`, `DirectoryConnection.enabled`, `DirectoryConnection.defaultRole`, `DirectoryConnection.policyRevision`, `DirectoryConnection.timestamps`, `DirectoryToken.connectionId`, `DirectoryToken.digest`, `DirectoryToken.issuedAt`, `DirectoryToken.expiresAt`, `DirectoryToken.revokedAt`, `DirectoryManagerGrant.teamId`, `DirectoryManagerGrant.userId`, `DirectoryManagerGrant.grantedById`, `DirectoryManagerGrant.timestamps`, `DirectoryRequestLog.connectionId`, `DirectoryRequestLog.timestamp`, `DirectoryRequestLog.method`, `DirectoryRequestLog.resource`, `DirectoryRequestLog.path`, `DirectoryRequestLog.query`, `DirectoryRequestLog.requestHeaders`, `DirectoryRequestLog.requestBody`, `DirectoryRequestLog.responseBody`, `DirectoryRequestLog.status`, `DirectoryRequestLog.duration`, `DirectoryRequestLog.requestId`, `DirectoryRequestLog.email`, `DirectoryRequestLog.externalId`.
- [X] T003 [P] Define provider presets, role enums and settings payloads in `shared/types/DirectorySync.ts` and centralize preview, GA, self-host opt-out and deployment entitlement in `server/utils/directoryEligibility.ts` and `server/env.ts`. Default new connections to disabled.
- [X] T004 [P] Implement bounded SCIM request parsing, media negotiation, response and error envelopes, supported filter parsing and projection in `server/routes/scim/protocol.ts` per `contracts/scim-v2.txt`. Preserve provider-specific diagnostic fields before normalization.
- [X] T005 [P] Implement reusable recursive diagnostic redaction in `server/logging/directoryRedaction.ts`, including headers, cookies, nested token fields, sensitive PATCH paths, URL secrets and malformed payloads. Apply it before persistence and suppress raw request details in general logging.
- [X] T006 Implement transactional durable delivery and retry/recovery primitives in `server/migrations/20261209000001-directory-delivery.js` and `server/queues/tasks/DirectoryDeliveryTask.ts` for the delivery intent in `data-model.md`. Deduplicate by transition, user or revision, encrypt credential-bearing mail data, and schedule non-fatally after commit.
- [X] T007 Extend directory connection provenance and nullable human actors in `server/models/Event.ts`, `server/presenters/event.ts` and `server/routes/api/events/events.ts`. Preserve normal activity filters and support committed directory writes plus human operator events.



## Phase 3 — US1 — Connect and delegate directory management (P1)

**Independent test** — Enable an eligible workspace, grant a member directory management, and connect an IdP. Verify its test request appears within one second, unrelated settings stay denied, rotation expires the old credential after one hour, and revocation or disablement takes effect immediately.
- [X] T008 [P] [US1] Write contract coverage for discovery, credential isolation, rotation, disablement, media types and per-token rate limits in `server/routes/scim/connection.test.ts`.
- [X] T009 [P] [US1] Write settings authorization and rollout matrix coverage in `server/routes/api/directorySync/settings.test.ts` for active delegation, direct access, preview, GA and self-host opt-out.
- [X] T010 [US1] Implement enable/disable, grant/revoke, provider choice and one-time token issuance in `server/commands/directoryConnection.ts` and `server/policies/directorySync.ts`. Serialize credential mutations and resource writes with connection state, apply the one-hour overlap, revoke older digests, and enforce APP permissions and actor attribution.
- [X] T011 [US1] Implement bearer verification, Redis ephemeral per-credential limits, safe failure envelopes and synchronous redacted request recording in `server/middlewares/scim.ts`. Mount discovery and the SCIM router in `server/routes/scim/index.ts` and `server/services/web.ts`. Record unattributed metrics without workspace payloads and record counts and latency by provider/status in `server/logging/Metrics.ts`.
- [X] T012 [US1] Implement APP-authenticated settings RPCs, overview counts and recent connection-test visibility in `server/routes/api/directorySync/settings.ts`, `server/routes/api/directorySync/schema.ts` and `server/routes/api/index.ts` per `contracts/settings.txt`.
- [X] T013 [US1] Wire Authentication enablement and Members delegation into `app/scenes/Settings/Authentication.tsx` and `app/scenes/Settings/Users.tsx`. Build the authorized Overview, provider guidance, copy controls and recent test-request status in `app/scenes/Settings/DirectorySync/Overview.tsx` and register navigation in `app/hooks/useSettingsConfig.ts`.



## Phase 4 — US2 — Provision a joiner before first sign-in (P1)

**Independent test** — Provision new and returning users in an SSO-only workspace. Verify case-insensitive reuse, first SSO linking, multiple-device direct sign-in, and rejection after expiry or address change.
- [X] T014 [P] [US2] Write user contract tests in `server/routes/scim/scim.test.ts` for normalization, scoped projection/filtering, stable pagination, identity conflicts, concurrent duplicate provisioning and atomic invalid PATCH rollback.
- [X] T015 [P] [US2] Write sign-in and mail lifecycle coverage in `server/routes/auth/directorySignin.test.ts` for reusable seven-day credentials, SSO-only sessions and concurrent generation changes.
- [X] T016 [US2] Add user bindings, profile title, indexed email matching and sign-in link storage in `server/migrations/20261209000002-directory-users.js`, `server/models/DirectoryUserBinding.ts`, `server/models/DirectorySigninLink.ts` and `server/models/User.ts`. Apply [data-model.md](data-model.md) to `DirectoryUserBinding.connectionId`, `DirectoryUserBinding.userId`, `DirectoryUserBinding.externalId`, `DirectoryUserBinding.explicitRole`, `DirectoryUserBinding.providerAttributes`, `DirectorySigninLink.userId`, `DirectorySigninLink.digest`, `DirectorySigninLink.purpose`, `DirectorySigninLink.recipientEmail`, `DirectorySigninLink.generation`, `DirectorySigninLink.issuedAt`, `DirectorySigninLink.expiresAt`, `User.id`, `User.email`, `User.title`.
- [X] T017 [US2] Implement deterministic locking and transactional identity resolution, onboarding, profile/title and email changes, safe avatar ingestion and durable mail intent in `server/commands/directoryUsers.ts` and `server/commands/userProvisioner.ts`. Enforce independent external identity and email resolution, preserve content, and coordinate competing email writers.
- [X] T018 [US2] Implement Users list, create, read, replace and patch in `server/routes/scim/users.ts` and `server/presenters/scimUser.ts` with contract pagination and always-returned projection fields, committed representations, read-only groups, explicit role validation, provider normalization and connection audit provenance.
- [X] T019 [US2] Deliver workspace-branded welcome and address-change mail through `server/emails/templates/DirectoryWelcomeEmail.tsx` and `server/emails/templates/DirectoryEmailChangedEmail.tsx`. Mount reusable credential redemption in `server/routes/auth/directorySignin.ts` with normal APP session completion from `server/utils/authentication.ts`, user-lock checks, fixed home redirect and no-referrer. Present title through `server/presenters/user.ts` and `app/scenes/Settings/Profile.tsx`.



## Phase 5 — US3 — Offboard and reactivate across workspaces (P1)

**Independent test** — With two approved workspaces and one unrelated same-domain workspace, use an alternate ID, suspend access within 60 seconds and preserve content, transfer an eligible integration, then reactivate and verify a fresh welcome and preserved independent suspensions.
- [X] T020 [P] [US3] Write linked-scope and lifecycle contract tests in `server/routes/scim/lifecycle.test.ts` for mutual approval, revocation, alternate IDs, prior email, rollback, DELETE scope, retries and protected admin state.
- [X] T021 [P] [US3] Write cutoff and handover coverage in `server/commands/directoryLifecycle.test.ts` for existing sessions, collaboration, API keys, OAuth access/refresh, daily notices, expiry and active-owner reauthorization.
- [X] T022 [US3] Add link, suspension provenance and handover persistence in `server/migrations/20261209000003-directory-lifecycle.js` and `server/models/DirectoryWorkspaceLink.ts`, `server/models/DirectorySuspension.ts` and `server/models/DirectoryHandover.ts`. Apply [data-model.md](data-model.md) to `DirectoryWorkspaceLink.teamIds`, `DirectoryWorkspaceLink.domains`, `DirectoryWorkspaceLink.approverIds`, `DirectoryWorkspaceLink.approvedAt`, `DirectoryWorkspaceLink.status`, `DirectorySuspension.connectionId`, `DirectorySuspension.userId`, `DirectorySuspension.suspendedAt`, `DirectorySuspension.source`, `DirectoryHandover.transitionId`, `DirectoryHandover.teamId`, `DirectoryHandover.previousOwnerId`, `DirectoryHandover.integrationId`, `DirectoryHandover.deactivatedAt`, `DirectoryHandover.expiresAt`, `DirectoryHandover.state`, `DirectoryHandover.successorId`, `DirectoryHandover.reassignedAt`.
- [X] T023 [US3] Implement mutual approval, explicit domains, revocation and stable authorized lookups in `server/commands/directoryWorkspaceLinks.ts`, `server/routes/api/directorySync/links.ts` and `app/scenes/Settings/DirectorySync/WorkspaceLinks.tsx`. Integrate with Authentication and recheck live scope inside writes.
- [X] T024 [US3] Implement atomic cross-workspace profile and activation changes, local DELETE, durable suspension provenance, generation invalidation, idempotent reactivation and last-active-admin protection in `server/commands/directoryLifecycle.ts`, `server/commands/directoryUsers.ts` and `server/routes/scim/users.ts`. Keep role/group effects local and expose provider and suspension time in `server/presenters/user.ts` and `app/scenes/Settings/Users.tsx`.
- [X] T025 [US3] Enforce durable revocation for web sessions, API keys, OAuth access and refresh, collaboration handshakes and existing live subscriptions. Wire generation-aware disconnect and recovery in `server/middlewares/authentication.ts`, `server/queues/processors/WebsocketsProcessor.ts` and `server/queues/processors/CollaborationAuthorizationProcessor.ts`, and integrate the OAuth lifecycle in `server/routes/oauth/index.ts`. Record time to effective cutoff in `server/logging/Metrics.ts`.
- [X] T026 [US3] Implement 14-day handover, idempotent eligibility/expiry, daily notices, APP admin Reassign and successor reauthorization in `server/commands/directoryHandover.ts`, `server/queues/tasks/DirectoryHandoverTask.ts`, `server/routes/api/directorySync/handover.ts` and `app/scenes/Settings/DirectorySync/Handover.tsx`. Transfer only eligible owner-backed integrations and audit both participants.



## Phase 6 — US4 — Enforce directory roles and groups (P1)

**Independent test** — Push a 1,000-member group, set competing mapped and explicit roles, remove memberships and change policy. Verify atomic membership and role changes, one-minute reconciliation, and rejection of managed local edits.
- [X] T027 [P] [US4] Write group and role contract tests for supported operations, 1,000-member atomicity, invalid/overlong payload rollback, role precedence, stale revisions and deletion in `server/routes/scim/groups.test.ts`.
- [X] T028 [P] [US4] Write local ownership and UI coverage for managed RPC and SSO edits, badges and disable/re-enable in `server/commands/directoryManagement.test.ts` and `app/scenes/Settings/DirectorySync/Roles.test.tsx`.
- [X] T029 [US4] Add binding, role mapping and scoped indexes in `server/migrations/20261209000004-directory-groups.js`, `server/models/DirectoryGroupBinding.ts` and `server/models/DirectoryRoleMapping.ts`. Apply [data-model.md](data-model.md) to `DirectoryGroupBinding.connectionId`, `DirectoryGroupBinding.groupId`, `DirectoryGroupBinding.externalId`, `DirectoryRoleMapping.connectionId`, `DirectoryRoleMapping.groupId`, `DirectoryRoleMapping.role`, `Group.name`, `GroupUser.groupId`, `GroupUser.userId`.
- [X] T030 [US4] Implement role precedence, last-admin protection with operator-visible blocked transitions and revision-aware recomputation within one minute in `server/commands/directoryRoles.ts` and `server/queues/tasks/DirectoryRoleTask.ts`. Apply across provisioning, group changes, deletion and reactivation with current memberships.
- [X] T031 [US4] Implement group contracts, indexed list/filter/projection and transactional set-based membership diffs with role recomputation and audit in `server/commands/directoryGroups.ts`, `server/routes/scim/groups.ts` and `server/presenters/scimGroup.ts`. Mount with Users and discovery in `server/routes/scim/index.ts`.
- [X] T032 [US4] Guard direct, bulk and SSO-side writes in `server/routes/api/users/users.ts`, `server/routes/api/groups/groups.ts` and `server/commands/userProvisioner.ts`. Present provider, managed names/email/roles and managed-group restrictions in `server/presenters/group.ts` and the members and group settings in `app/scenes/Settings/Users.tsx`, `app/scenes/Settings/Groups.tsx` and `app/scenes/Settings/GroupMembers.tsx`.
- [X] T033 [US4] Implement role settings validation, human audit and revision responses in `server/routes/api/directorySync/roles.ts` and the operator controls in `app/scenes/Settings/DirectorySync/Roles.tsx`.



## Phase 7 — US5 — Diagnose a failed request (P2)

**Independent test** — Send mixed outcomes, intersect filters, inspect request and response detail, and match streamed JSON to viewed entries. Confirm secrets are redacted and scope and 30-day retention hold.
- [X] T034 [P] [US5] Write view/export contract coverage for workspace isolation, AND filters, fixed cutoff, redaction and streamed shape in `server/routes/api/directorySync/logs.test.ts`.
- [X] T035 [P] [US5] Write log filter, failure detail and download UI coverage in `app/scenes/Settings/DirectorySync/Log.test.tsx`.
- [X] T036 [US5] Implement shared scoped, indexed filters, time/ID cursor pagination and fixed-cutoff JSON export with disconnect handling in `server/models/DirectoryRequestLog.ts` and `server/routes/api/directorySync/logs.ts`. Use identical record presentation and deny unauthorized APP access.
- [X] T037 [US5] Implement bounded 30-day log cleanup and retired-digest maintenance via `server/queues/tasks/DirectoryRetentionTask.ts`. Enforce the logical cutoff in views and export even with delayed cleanup.
- [X] T038 [US5] Implement combined filters, failure details and streamed download in `app/scenes/Settings/DirectorySync/Log.tsx` and register the tab alongside Overview and Roles.



## Phase 8 — Polish and cross-cutting verification
- [X] T039 Run targeted Vitest, types and lint from `specs/001-scim-directory-sync/quickstart.md` and `package.json`. Validate Okta, Entra, JumpCloud and OneLogin, 9,000 unique paged records, the under-40-minute Entra cycle, 25 requests/sec without throttling, audit attribution and median under five seconds / p99 under 60 seconds for effective suspension.
- [ ] T040 Wire eligible workspace connection tracking in `server/logging/Metrics.ts` and capture the adoption and offboarding support reporting baselines in `quickstart.md` using existing reporting facilities to evaluate SC-001 and SC-003 after launch.


## Dependencies and execution order

- Setup → Foundation → US1 → US2 → US3 → US4 → full acceptance.
- US5 depends on US1 request capture and authorization. Its implementation can proceed alongside US2–US4 after US1, with full resource failure scenarios verified once those routes are available.
- US2 establishes user binding and notification behavior. US3 extends it with linked scope and activation changes. US4 extends local role and membership evaluation across those lifecycle operations. Each story has its own acceptance scenario.
- In each story, write the listed tests first and confirm they fail against the missing behavior. Implement persistence before commands and wire routes and UI after the underlying operations work.

| Story | Parallel example |
| --- | --- |
| US1 | T008 discovery and credential tests alongside T009 settings authorization and rollout tests |
| US2 | T014 user protocol tests alongside T015 sign-in and mail tests |
| US3 | T020 linked-scope tests alongside T021 cutoff and handover tests |
| US4 | T027 group protocol tests alongside T028 local ownership and UI tests |
| US5 | T034 log API tests alongside T035 log UI tests |

## Implementation strategy

Deliver connection setup and delegation first. Demo provider selection, discovery, token rotation and a visible connection check after US1. Add joiner provisioning, offboarding and role/group enforcement for the full P1 increment. Deliver filtered diagnostics after request capture is available. Run the final quickstart checks across the integrated feature before release.
