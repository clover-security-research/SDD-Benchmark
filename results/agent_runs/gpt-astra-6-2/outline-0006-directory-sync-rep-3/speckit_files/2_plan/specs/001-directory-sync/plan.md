# Implementation Plan: Directory Sync

**Feature** `001-directory-sync` · **Checkout** detached HEAD · **Date** 2026-12-25 · **Specification** [Directory Sync](spec.md)

## Summary

Add workspace-scoped SCIM 2.0 provisioning to Outline 1.16. A committed user or group write updates the same PostgreSQL records used for login and collection access. Interactive suspension spans only mutually approved, directly domain-linked workspaces. Integration credentials have their own 14-day handover. Workspace settings expose setup, roles and redacted diagnostics to admins and explicitly delegated managers.

## Technical context

| Area | Choice and target |
| --- | --- |
| Runtime | Repository Node 26 development environment, Yarn 4.18, strict TypeScript 7. Koa 3, Sequelize 6, PostgreSQL, ephemeral Redis, Bull 4. |
| Application | React 19, MobX 6, styled-components, existing RPC API and policies. Socket.IO and Hocuspocus handle separate real-time connections. Cloud and self-hosted web, worker, websocket, collaboration and cron services. |
| Verification | Collocated Vitest 4 tests using Postgres/Redis, Koa request tests, browser and IdP acceptance, operational timings. |
| Capacity | 9,000 user lookups in 40 minutes, bursts of 25/s, limit 50/s per token, stable 100-row import pages, atomic 1,000-member changes. |
| Deadlines | Suspension median <5s and p99 <60s, every interactive session denied within 60s. Configuration-wide roles converge within 1 minute. Setup test request visible within 1 second. |

## Constitution check

Before research: `.specify/memory/constitution.md` is an unratified template with no normative principles. The repository instructions and feature requirements apply. The design uses existing services, policy boundaries and transaction conventions.

After design: pass. The contracts scope every provider and operator request, the data model specifies locking and after-commit effects, and the validation guide covers concurrent writers, real-time disconnects and direct authorization checks. No exception to a ratified gate is required.

## Project structure

| Repository location | Planned responsibility |
| --- | --- |
| server/services/web.ts, server/routes/scim/, server/routes/api/, server/routes/auth/ | SCIM subapplication, management RPCs, welcome exchange. |
| server/models/, server/migrations/, server/commands/, server/policies/, server/presenters/ | Connection, bindings and lifecycle commands, access checks and wire shapes. |
| server/middlewares/, server/utils/, server/services/, server/queues/processors/ | Session and integration authentication, disconnects, collection invalidation and credential transfer. |
| server/queues/tasks/, server/emails/templates/, server/logging/ | Reconciliation, handover, cleanup, delivery and measurements. |
| app/scenes/Settings/, app/hooks/useSettingsConfig.ts, app/stores/, app/routes/, shared/types/ | Delegated navigation, overview, members, setup, roles and diagnostics. |
| specs/001-directory-sync/ | [Decisions](research.md), [data model](data-model.md), [provider contract](contracts/scim.md), [operator contract](contracts/management.md), [validation guide](quickstart.md). |

## Implementation sequence and acceptance boundaries

1. **Authorization and persistence (FR-003, 028–030).** Ship additive migrations and a server eligibility resolver first. SCIM_ENABLED=false wins everywhere. Self-hosted 1.16 defaults on for availability, with admin enablement per workspace. In cloud require directorySync plus the deployment's stable pilot IDs for Halvorsen, Arcadia and Pinecrest from 15 March 2027 until GA on 1 June, then Business/Enterprise entitlement. Recheck availability on every action. Distinguish manager, admin and direct bilateral peer authority. Lock/check connection state for token rotation and every resource write.
2. **Protocol and identity (FR-001–010, 021–023, 031).** Mount the provider subapp before application routes. Authenticate before scoped queries, apply a bounded parser sized for 1,000 members and sanitize received payloads independently of provider normalization. Share one command per resource across PUT/PATCH and DELETE transitions. Keep canonical UUIDs, stable pagination and unique bindings. Key list cache by connection/team, authorized peer IDs and their current revisions, filter, resource, projection and paging. Check scope before cache access, use a 10-minute TTL, and bypass it for ID reads. Disable cache on Redis cache failure and query Postgres.
3. **Access and ownership (FR-011–014).** Materialize the explicit role, highest mapped role or default in that order. Use the existing User role update hooks and the actual GroupUser membership path. Reconcile config-wide changes with prioritized versioned batches and a retry sweeper. Protect managed fields in userProvisioner, groupsSyncer, SyncUserGroupsTask and local mutation paths. Check competing configuration and membership writes against the latest revision.
4. **Offboarding and welcome (FR-015–020).** Rotate the per-user JWT secret, invalidate email/verification challenges and reject suspended users before any new interactive grant. Emit a contextual users.suspend event per affected account. WebsocketsProcessor and CollaborationAuthorizationProcessor eject active sessions. Add bounded periodic revalidation (at most 30 seconds) for missed events. Distinguish SCIM events in UserSuspendedProcessor so existing OAuth credentials enter handover. Validate each grandfathered API key/access or refresh grant at use time, including MCP, against its item, prior scopes, validity, workspace and original resource permissions. Limit access to the intersection of original rights and current policy for the acting owner, including list filtering and object writes. Preserve original grant lineage across refresh, disallow interactive exchange or minting extra credentials, and deny at the deadline even if cron is down. Use a resource/operation allowlist snapshot for permissions that ownership transfer could enlarge. Revocation and normal expiry still take precedence. Daily reminders and welcome delivery follow committed transitions.
5. **Operations and rollout (FR-024–027, 032).** Capture bounded structured exchanges and durations, redact recursively including PATCH path/value pairs, request query, headers, cookies and echoed secrets before any queue or storage. On malformed input record safe parse metadata. After response completion dispatch sanitized entries to a retryable writer with unique request IDs. Track dispatch failure, retry backlog and dropped entries. Publish the lightweight last-request marker independently of full indexing. Log method, resource path, status, duration and attributable team. Tag request counters, cache hits/misses and latency distributions by provider/status with bounded cardinality. Extend server/logging/Metrics.ts for distributions. Measure suspension from receipt to verified disconnect/denial per affected account. Audit directory mutations with actor “Directory sync”, source scim and connection ID; preserve the human actor for rotation and mapping edits.
6. **Release evidence.** Before 7 May freeze exercise institutional pilot configuration, rollback/disable and data preservation. Before GA collect four provider validation reports, timing/load results and the delegated setup and pre-SSO welcome journeys. Track connected eligible Business/Enterprise teams with >100 members at GA+90 days (target ≥30%) and offboarding ticket counts in the first full quarter versus the preceding quarter (target ≥60% reduction).

## Complexity tracking

The design stays within the existing deployment. Durable effect records, per-credential ceilings and bilateral approvals implement the feature's delivery, handover and workspace authority requirements.
