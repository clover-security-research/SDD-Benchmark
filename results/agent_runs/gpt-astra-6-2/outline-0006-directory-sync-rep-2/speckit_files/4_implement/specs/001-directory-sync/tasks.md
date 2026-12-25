---
description: "Directory sync implementation tasks for Outline 1.16"
---

# Tasks: Directory sync for Outline 1.16

Use [the specification](spec.md) for acceptance, [the plan](plan.md) and [research](research.md) for implementation decisions, and the [SCIM](contracts/scim.md) and [management](contracts/management.md) contracts for wire behavior. Paths are relative to the repository root. Each parallel example assumes the preceding prerequisites have landed. Model references below use the record and field labels from [the data model](data-model.md), including its descriptive labels.

## Phase 1 — Setup

Establish shared contract types and reproducible workspace fixtures.

- [X] T001 [P] Define provider presets, role wire values, resource schemas and management payload types in `shared/types/directorySync.ts` from both contracts.

- [X] T002 [P] Add reusable fixture builders in `server/test/directorySync.ts` for A/B/C directly overlapping, D transitively related, an unrelated tenant, scoped sessions, grants and a second admin as described in quickstart.md.

## Phase 2 — Foundation

Complete this phase before starting a story. Provide the persistence, authority and transaction boundaries used by all four stories.

- [X] T003 Generate the additive Sequelize migration with Yarn CLI in `server/migrations/` (planned filename `server/migrations/20261225130000-create-directory-sync.js`). Create the tables, composite workspace references, partial uniqueness and indexes from the data model. Inspect live team/lower(email) collisions before enforcing uniqueness and surface ambiguous rows for resolution without merging. Preserve existing accounts and SSO links.

- [X] T004 [P] Define and register connection, token and delegation models starting in `server/models/DirectoryConnection.ts` and `server/models/index.ts`. Implement `DirectoryConnection.id`, `DirectoryConnection.teamId`, `DirectoryConnection.creatorId`, `DirectoryConnection.enabled`, `DirectoryConnection.provider preset`, `DirectoryConnection.defaultRole`, `DirectoryConnection.configRevision`, `DirectoryConnection.lastRequestAt`, `DirectoryConnection.timestamps`, `DirectoryToken.connectionId`, `DirectoryToken.opaque lookup digest`, `DirectoryToken.issuedAt`, `DirectoryToken.slot`, `DirectoryToken.expiresAt`, `DirectoryManager.teamId`, `DirectoryManager.userId`, `DirectoryManager.grantedById`, `DirectoryManager.grantedAt` as defined in [data-model.md](data-model.md).

- [X] T005 [P] Implement the server availability decision in `server/utils/directorySyncAvailability.ts` and `server/env.ts` for self-host defaults, SCIM_ENABLED, flagged pilot IDs and authoritative cloud subscription eligibility. Expose the capability to presenters and use it in provisioning, management and optional workers while honoring committed revocations.

- [X] T006 Implement admin enable/disable and delegation, manager provider selection and locked token issuance/rotation in `server/routes/api/directorySync/index.ts`, with APP authentication, validated inputs, per-request abilities in `server/policies/team.ts`, actor audit, no-store one-time responses and immediate token invalidation on disable. Mount in `server/routes/api/index.ts`.

- [X] T007 Mount the shared-host SCIM Koa app before the generic limiter and SPA fallback in `server/main.ts`, `server/services/web.ts` and `server/routes/scim/index.ts`. Authenticate discovery and resources by enabled bearer digest, enforce independent Redis ephemeral quotas and implement contract media types, bounded parsing, error envelopes, retry and challenge headers.

- [X] T008 [P] Implement collection and individual discovery responses and protocol capabilities in `server/routes/scim/discovery.ts`; implement allowlisted equality, bound values, projections, pagination and ordered PATCH candidate parsing in `server/routes/scim/schema.ts` per contracts/scim.md.

- [X] T009 [P] Implement transaction-backed outbox records and register a recoverable Bull dispatcher in `server/models/DirectoryWork.ts`, `server/queues/tasks/DispatchDirectoryWorkTask.ts` and `server/queues/tasks/index.ts`. Commit work with state, enqueue non-fatally after commit, periodically drain pending work with bounded concurrency, deduplicate recipient transitions, reconcile uncertain mail delivery and discard superseded work. Implement `DirectoryWork.id`, `DirectoryWork.kind`, `DirectoryWork.subjectId`, `DirectoryWork.transition/revision`, `DirectoryWork.redacted or minimal payload`, `DirectoryWork.createdAt`, `DirectoryWork.attempts`, `DirectoryWork.deliveredAt` as defined in [data-model.md](data-model.md).

- [X] T010 [P] Implement direct-domain scope resolution, local-first exact email lookup, stable sibling order, deterministic row locking and post-lock scope/authority rechecks in `server/commands/directoryScope.ts`. Serialize identity creation with ordinary provisioning in `server/commands/userProvisioner.ts`.

- [X] T011 Implement revision-backed list queries in `server/storage/directoryListCache.ts` and `server/models/DirectoryWorkspaceRevision.ts`. Key by connection, ordered scope and generations plus normalized query, use one snapshot for generation/count/UUID page and bypass reuse when tracking is unavailable. Advance revisions on relevant local user, group, assignment and domain writes in their transactions. ID reads bypass cache. Implement `Workspace directory revision.teamId`, `Workspace directory revision.revision` as defined in [data-model.md](data-model.md).

## Phase 3 — US1 · Offboard a colleague in one step (P1, MVP)

**Independent check.** Seed a connection and three matching accounts with open editors. Unassign once. Measure denial and disconnect in all three within 60 seconds, verify another reader retains the documents, then transfer one credential and check the other at day 14.

- [X] T012 [P] [US1] Specify DELETE, inactive PATCH and full replacement, retry, sibling rollback, last-admin protection and live session termination in `server/routes/scim/offboarding.test.ts` using the multi-workspace fixtures.

- [X] T013 [P] [US1] Specify credential use/refresh, cleanup compatibility and competing expiry, reassignment and reactivation transactions in `server/queues/tasks/CleanupDemotedUserTask.test.ts` and `server/routes/oauth/index.test.ts`.

- [X] T014 [US1] Implement account transition state on `server/models/User.ts` and in `server/commands/directoryLifecycle.ts`. Preserve documents and desired assignments, original suspension timestamp on retry and provider provenance. Rotate interactive secrets, invalidate welcome generation, stage per-user suspension events and audit source scim/connection atomically across peers. Reject last-active-admin loss. Implement `Account directory lifecycle.userId`, `Account directory lifecycle.latest suspensionSourceConnectionId`, `Account directory lifecycle.providerAtSuspension`, `Account directory lifecycle.suspendedAt`, `Account directory lifecycle.linkGeneration`, `Account directory lifecycle.transitionId`, `User.suspendedAt` as defined in [data-model.md](data-model.md).

- [X] T015 [US1] Snapshot only existing keys and grant families under credential mint/refresh locks in `server/models/DirectoryHandover.ts`. Assign stable legacy families, preserve native expiry/revocation, close pending handovers on timely reactivation and make expired revocation permanent. Implement `DirectoryHandover.teamId`, `DirectoryHandover.suspendedUserId`, `DirectoryHandover.transitionId`, `DirectoryHandover.apiKeyId`, `DirectoryHandover.OAuth grant family`, `DirectoryHandover.expiresAt`, `DirectoryHandover.status`, `DirectoryHandover.reassignedToId`, `DirectoryHandover.resolvedAt` as defined in [data-model.md](data-model.md).

- [X] T016 [US1] Enforce interactive denial on authentication/reconnect and credential-specific grace on every key use and OAuth access/refresh in `server/middlewares/authentication.ts` and `server/routes/oauth/index.ts`. Preserve existing queued inputs and pending grants in `server/queues/processors/UserSuspendedProcessor.ts` and `server/queues/tasks/CleanupDemotedUserTask.ts`.

- [X] T017 [US1] Disconnect each suspended account via `server/queues/processors/WebsocketsProcessor.ts` and `server/queues/processors/CollaborationAuthorizationProcessor.ts`; bound live authorization rechecks for missed notifications in `server/collaboration/AuthenticationExtension.ts` and the websocket service.

- [X] T018 [US1] Wire local DELETE and deactivation PUT/PATCH in `server/routes/scim/users.ts`, including JumpCloud and Entra forms. Validate the complete candidate and reject unsupported or conflicting accompanying changes before transitioning. Return the contracted committed response.

- [X] T019 [US1] Deliver the daily admin digest with credential labels and deadlines from `server/queues/tasks/DirectoryHandoverDigestTask.ts` and `server/emails/templates/DirectoryHandoverEmail.tsx`. Implement admin-only list and reassign actions in `server/routes/api/directorySync/index.ts` with locked eligibility, active same-team ownership, scope and deadline checks.

- [X] T020 [US1] Wire the authenticated Reassign destination in `app/scenes/Settings/DirectoryHandover.tsx` and surface suspension provider/time in `app/scenes/Settings/Users.tsx` via `server/presenters/user.ts`. Verify the email opens the correct workspace item.

## Phase 4 — US2 · Start with the right account (P1)

**Independent check.** Provision through OneLogin into an SSO-only workspace. Redeem one email on two devices and link verified SSO to the same UUID. Repeat with mixed-case existing email and check address-change delivery and invalidation.

- [X] T021 [P] [US2] Cover provider shapes, identity races, case-insensitive linking, list isolation, projection, sibling IDs and rollback on collision or missing local counterpart in `server/routes/scim/users.test.ts`.

- [X] T022 [P] [US2] Cover two-device sign-in, SSO linking, expiry, address reversal, suspension/reactivation and duplicate or rolled-back delivery in `server/routes/auth/directoryWelcome.test.ts`.

- [X] T023 [US2] Implement directory bindings in `server/models/DirectoryPerson.ts` and canonical profile persistence in `server/models/User.ts`. Implement `DirectoryPerson.userId`, `DirectoryPerson.connectionId`, `DirectoryPerson.externalId`, `DirectoryPerson.suppliedRole`, `DirectoryPerson.givenName`, `DirectoryPerson.familyName`, `DirectoryPerson.formattedName`, `DirectoryPerson.desiredPhoto`, `DirectoryPerson.profileRevision`, `User.email`, `User.name`, `User.title` as defined in [data-model.md](data-model.md).

- [X] T024 [US2] Implement transactional link/create, replace and ordered patch in `server/commands/directoryPersonProvisioner.ts`. Validate resulting primary email/userName, role and external identity, normalize four provider dialects, propagate shared profile/activity by old email, preserve sibling-local ownership/roles, and queue only committed welcome, change mail and revision-checked SSO-style photo import. Use latest local grants on reactivation.

- [X] T025 [US2] Complete Users CRUD and scoped, stable filtered lists in `server/routes/scim/users.ts` and `server/routes/scim/presentUser.ts`. Implement retry/link status, Location, schema/meta, role and read-only groups, PUT omission rules and patch mutability errors per the SCIM contract.

- [X] T026 [US2] Implement reusable generation-bound welcome grants in `server/commands/directoryWelcome.ts`, usual workspace sender and exact email-change heading in `server/emails/templates/DirectoryWelcomeEmail.tsx`. Connect work handlers and mount workspace-bound redemption in `server/routes/auth/index.ts`, checking purpose, address, generation, expiry and active state before issuing a normal session and opening home.

- [X] T027 [US2] Preserve verified first SSO linking without overriding managed profile values in `server/commands/userProvisioner.ts`. Expose title through `server/presenters/user.ts` and the ordinary profile view, keeping provider badges in management scenes.

## Phase 5 — US3 · Govern roles and groups from the directory (P1)

**Independent check.** Push Admin and Guest groups for a managed person, remove Admin and inspect effective role and collection access immediately. Confirm sibling roles stay intact, mapping edits converge within one minute and local group edits are denied.

- [X] T028 [P] [US3] Cover Groups CRUD, stable IDs, projected lists, filtered removals, stale cache, last-admin conflict and atomic 1,000-member changes in `server/routes/scim/groups.test.ts`.

- [X] T029 [P] [US3] Cover setRoles, role precedence, concurrent revision changes, suspended/Guest assignments and manual, bulk and SSO ownership guards in `server/commands/directoryRoles.test.ts`.

- [X] T030 [US3] Register group bindings, desired memberships and mappings in `server/models/DirectoryGroup.ts`, `server/models/DirectoryAssignment.ts` and `server/models/DirectoryRoleMapping.ts` with associations to existing groups and accounts. Implement `DirectoryGroup.groupId`, `DirectoryGroup.connectionId`, `DirectoryGroup.externalId`, `Group.name`, `DirectoryAssignment.groupId`, `DirectoryAssignment.userId`, `DirectoryRoleMapping.connectionId`, `DirectoryRoleMapping.external group identity`, `DirectoryRoleMapping.role` as defined in [data-model.md](data-model.md).

- [X] T031 [US3] Implement role precedence, last-admin checks and effective GroupUser/collection grant reconciliation in `server/commands/directoryRoles.ts`. Integrate with user writes, suspension and reactivation; invalidate permissions and revisions in the same transition.

- [X] T032 [US3] Implement atomic member validation/diff, stable external identity, group deletion with per-item events, local role recomputation and immediate access changes in `server/commands/directoryGroupProvisioner.ts`. Mount Groups CRUD and paged/projected reads in `server/routes/scim/groups.ts`.

- [X] T033 [US3] Implement setRoles with complete mapping validation, last-admin preflight, actor audit and config revision in `server/routes/api/directorySync/index.ts`. Run bounded revision-aware sweeps in `server/queues/tasks/DirectoryRoleSweepTask.ts`; membership writes use current config under lock.

- [X] T034 [US3] Enforce enabled-connection ownership across member/self-service edits, bulk changes, group writes, membership operations and login-time group sync in `server/routes/api/users/users.ts`, `server/routes/api/groups/groups.ts`, `server/routes/api/groupMemberships/groupMemberships.ts` and `server/commands/groupsSyncer.ts`; expose matching abilities and restore local control on disable.

- [X] T035 [US3] Register a manager-accessible Roles scene in `app/hooks/useSettingsConfig.ts` and `app/scenes/Settings/DirectoryRoles.tsx`. Expose default and stable group mappings. Show management-only badges/read-only fields and suppress disallowed actions in `app/scenes/Settings/Users.tsx`, `app/scenes/Settings/Profile.tsx` and `app/scenes/Settings/GroupMembers.tsx`, including list actions.

## Phase 6 — US4 · Delegate setup and diagnose a failure (P2)

**Independent check.** Delegate to an ordinary member, connect Entra, observe the test within one second, rotate twice, edit a mapping and export a filtered failure. Compare all matching details and check immediate denial after revocation and unchanged billing/security privileges.

- [X] T036 [P] [US4] Exercise management contract permissions, token windows and quota, snapshot paging/export, redaction, retention and revocation in `server/routes/api/directorySync/directorySync.test.ts`.

- [X] T037 [P] [US4] Specify diagnostic capture with unknown nested fields, PATCH path/value secrets, malformed requests, queue saturation and service-only unattributable failures in `server/routes/scim/diagnostics.test.ts`.

- [X] T038 [US4] Implement scoped exchange model, indexed filter keys and committed ingestion watermark in `server/models/DirectoryExchange.ts`. Implement `DirectoryExchange.id`, `DirectoryExchange.teamId`, `DirectoryExchange.connectionId`, `DirectoryExchange.provider`, `DirectoryExchange.receivedAt`, `DirectoryExchange.method`, `DirectoryExchange.resource`, `DirectoryExchange.path`, `DirectoryExchange.query`, `DirectoryExchange.status`, `DirectoryExchange.durationMs`, `DirectoryExchange.scrubbed headers/request/response JSON`, `DirectoryExchange.searchable email/externalId values` as defined in [data-model.md](data-model.md).

- [X] T039 [US4] Attach bounded async diagnostic capture to every SCIM outcome in `server/routes/scim/diagnostics.ts`. Scrub path, query, headers, bodies and patch values before enqueue/logging, retain provider shapes, index request-wide identifiers, record duration and monitor drops/visibility lag. Use service-only diagnostics when no workspace is attributable.

- [X] T040 [US4] Implement info, listLogs, logInfo and exportLogs in `server/routes/api/directorySync/index.ts` with workspace/retention predicates, intersected filters, stable watermark and a shared full detail presenter in `server/presenters/directoryExchange.ts`. Include overview counts, last request and trailing-day errors. Register daily deletion in `server/queues/tasks/DirectoryLogCleanupTask.ts`.

- [X] T041 [US4] Add typed management operations in `app/stores/DirectorySyncStore.ts`, admin enable and delegation controls in `app/scenes/Settings/Authentication.tsx` and `app/scenes/Settings/Users.tsx`, and capability-based direct navigation in `app/hooks/useSettingsConfig.ts`.

- [X] T042 [US4] Build responsive Overview, provider guides and one-time URL/token copy and rotation in `app/scenes/Settings/DirectorySync.tsx`. Link Roles, describe provider-specific setup and verification for all four presets, and show filtered, paged log summaries, details, empty state and matching JSON download in `app/scenes/Settings/DirectoryLog.tsx`.

## Phase 7 — Polish and release qualification

Run these checks after integration. External tenant runs and post-GA measurements have their own calendar and access prerequisites.

- [X] T043 Instrument counts by provider/status, p50/p99 latency, list cache hits and time from receipt to enforced suspension/disconnect in `server/logging/directorySync.ts`. Verify scrubbed workspace diagnostics, mapping and ingestion lag against quickstart.md.

- [X] T044 Run the targeted Vitest, type, lint, format, browser, concurrency, cache and load checks in `specs/001-directory-sync/quickstart.md`. Record 9,000-person reconciliation time, stable pages of 100, 25 requests/s bursts, quota and valid/invalid 1,000-member results. Check suspension median <5s and p99 <60s.

- [ ] T045 Run all four published vendor suites with the shipped presets in vendor test tenants and record suite/version, date and result in `specs/001-directory-sync/quickstart.md`. Verify migration-first and compatible reader-before-producer rollout, disable, rollback and outstanding security work.

- [ ] T046 Record rollout and outcome checks in `specs/001-directory-sync/quickstart.md`: verify March 15 pilot flags for Halvorsen, Arcadia and Pinecrest, May 7 freeze and June 1 Business/Enterprise GA in 2027. Validate the cloud source of entitlement, measure SC-001 at GA+90 days and compare offboarding tickets across the specified quarters for SC-003.

## Dependencies and parallel execution

Setup → foundation → US1 → US2 → US3 → US4 → qualification is the delivery order. The Users route grows across US1 and US2. US3 integrates role materialization into that lifecycle. US4 reuses the management RPC and Roles screen. Seed managed rows, mappings and credentials for acceptance checks before their setup screens are available.

| Story | Parallel example after prerequisites land | Integration point |
| --- | --- | --- |
| US1 | T012 offboarding contracts alongside T013 credential races | Join before exercising the suspension transaction. |
| US2 | T021 user wire contracts alongside T022 welcome redemption cases | Use the committed account UUID in both flows. |
| US3 | T028 group contracts alongside T029 role/authority cases | Verify group mutations update effective access before response. |
| US4 | T036 management contracts alongside T037 capture cases | Compare one stored exchange through detail and export. |

## Implementation strategy

Deliver setup, foundation and US1 as the offboarding MVP. Demonstrate it with pre-existing accounts, an open editor and both credential families. Add US2 for onboarding, US3 for directory-owned assignments, then US4 for delegated self-service. Run each story’s independent check before integration. Keep production traffic gated through release qualification.

T045 and T046 remain open. The implementation qualification section of [quickstart.md](quickstart.md) records local results, the missing external tenant and billing evidence, and the future observation windows.
