# Implementation Plan: Directory sync for Outline 1.16

**Feature identifier** `001-directory-sync` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Expose Users, Groups and discovery at the shared host’s `/scim/v2`. A workspace token identifies the connection. PostgreSQL commits identity, group access and revocation state together. Dedicated directory-management abilities control the settings UI and its RPC methods. Preserve the account and its documents through suspension, terminate interactive sessions across directly linked workspaces, and allow a time-limited handover of existing integration credentials.

## Technical context

| Area | Design target |
| --- | --- |
| Runtime | Existing TypeScript 7, supported Node versions in package.json, Yarn 4.18, Koa 3, Sequelize 6 and PostgreSQL |
| Client and services | Responsive React 19, MobX 6, styled-components; existing Bull 4 workers, Redis, Socket.IO and Hocuspocus collaboration |
| Validation | Colocated Vitest suites, real PostgreSQL/Redis concurrency tests, browser sessions, provider acceptance runs and load measurements |
| Capacity | 9,000 people in a 40-minute reconciliation; stable 100-person pages, bursts at 25 requests/s, atomic 1,000-member changes; 50 requests/s/token |
| Deadlines | Diagnostic visibility within one second, mapping convergence within one minute, suspension median under five seconds and p99 under 60 seconds; welcome seven days, handover 14 days, logs 30 days |

## Constitution check

Before research, `.specify/memory/constitution.md` contained an unratified template with no enforceable principles. Repository guidance applies. After design, all planned changes fit existing service boundaries, use scoped policies and transactions, follow existing async task and testing conventions, and require no new runtime service. Both checks pass with no exceptions.

## Project structure

| Repository path | Planned responsibility |
| --- | --- |
| server/main.ts, server/services/web.ts, server/routes/scim/ | Shared-host routing before ordinary web fallback and the generic rate limiter; bearer auth, provider normalization, discovery, errors and presenters |
| server/commands/, server/models/, server/migrations/, server/storage/ | Identity resolution, atomic group/profile transitions, additive schema and indexes, revisioned query dependencies |
| server/routes/api/, server/policies/, server/presenters/ | Manager delegation and settings RPC, protected logs/export, guards on manual and self-service writes |
| server/routes/auth/, server/routes/oauth/, server/middlewares/, server/collaboration/ | Welcome redemption, SSO linking, interactive revocation, credential check and transfer |
| server/queues/processors/, server/queues/tasks/, server/emails/templates/, server/logging/ | Per-account suspension events, active-session disconnects, grant handover, post-commit mail and photos, retention and metrics |
| app/scenes/Settings/, app/hooks/useSettingsConfig.ts, app/stores/, shared/types/ | Authentication toggle, Members and Groups ownership state, Directory sync settings, profile title, shared typed inputs |
| specs/001-directory-sync/ | [Research](research.md), [data model](data-model.md), [SCIM contract](contracts/scim.md), [management contract](contracts/management.md), [validation guide](quickstart.md) |

## Implementation boundaries and verification

| Specification coverage | Implementation and evidence required |
| --- | --- |
| FR-001–005 | Validate and normalize the four provider dialects at the wire boundary. Use allowlisted filter/projection parsing and indexed, deterministic queries. Exercise discovery, paging, bad filters, token overlap and rate limits against the wire contract. |
| FR-006–014, FR-021–023 | Compute a single target set using direct domains and pre-change email. Keep membership and role calculations local. Enforce ownership through commands, APIs, SSO sync and UI. Verify sibling collision rollback, guest assignments, last-admin protection, latest membership on reactivation and immediate loss of collection access. |
| FR-015–020 | Issue a purpose-bound welcome action after commit, redeem on the recipient workspace using its normal cookie/session mechanism. Validate signed purpose, expiry, generation, active account and address on every use. Redact links in logs. Keep ordinary SSO verification. Publish users.suspend for each account to WebsocketsProcessor and CollaborationAuthorizationProcessor; use bounded live-session revalidation as fallback if notification is missed. Check account state when authenticating, refreshing or reconnecting. |
| FR-020 | Change UserSuspendedProcessor and CleanupDemotedUserTask to honor eligible directory handovers during ordinary cleanup, including already queued jobs. Only the enumerated key/grant paths receive grace; enforce normal scope, permissions and native expiry. Daily admin mail lists credential labels/deadlines with an authenticated Reassign action. |
| FR-024–031 | Capture scrubbed exchanges outside the response critical path, bound the diagnostic queue and monitor drops/lag. Share one scoped filter query and presenter across log list/detail/export. Record lifecycle events as source scim + connection, and human configuration/token events with the actual actor. Export metrics through existing logging/metrics facilities; measure disconnect completion as well as commit latency. |
| FR-028–032 | Admin-only enable/disable and manager grants. Check server-side availability and effective delegation on every operation. Gate cloud pilots with directorySync on March 15, 2027 (Halvorsen, Arcadia, Pinecrest), freeze May 7 and release to Business and Enterprise June 1. Default self-hosted 1.16 availability on; SCIM_ENABLED=false disables the surface and service. |
| SC-001–006 | Count distinct connected eligible cloud teams above 100 members at GA+90 days (target 30%). Compare offboarding-tagged ticket counts in the full quarters before/after GA (target 60% reduction). Gate release on provider suites, role/delegation isolation, multi-device onboarding, suspension percentiles and reconciliation load in the validation guide. |

## Deployment and recovery

Deploy additive migrations before enabling traffic. Leave existing workspaces locally managed until their admin enables sync. Register compatible worker readers and credential/suspension checks before opening the endpoint; deploy readers before producers for persisted job formats. Validate staged cloud entitlements against subscription data. Roll back availability through the server gate while keeping account state, credential deadlines and already committed security work enforced. Removing a workspace connection’s authority clears both tokens immediately and restores local editing. Keep new tables during application rollback to preserve ownership and audit history.
