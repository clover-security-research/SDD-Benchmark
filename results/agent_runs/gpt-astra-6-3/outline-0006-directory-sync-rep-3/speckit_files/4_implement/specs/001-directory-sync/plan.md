# Implementation Plan — Directory Sync

**Branch** `001-directory-sync` (Spec Kit identifier, detached checkout a172a1775)  
**Date** 2026-12-25  
**Input** [Feature specification](spec.md)

## Summary

Implement inbound SCIM 2.0 for Outline 1.16 with a dedicated bearer-only Koa router and session-based settings RPCs. Keep Outline users and groups authoritative for access. Persist directory ownership separately. Commit all affected workspace changes together and deliver external effects after commit.

## Technical Context

- **Language and platform** — Strict TypeScript 7, Node.js 22.23.5+ on the supported 22 line or repository-supported 24/26 versions. Cloud and self-hosted web service with responsive browser client.
- **Dependencies** — Existing Koa, validation middleware, Sequelize 6, Redis, queue workers, React 19, React Router, MobX, styled-components and mail templates. No additional service required.
- **Storage** — PostgreSQL primary for identities, grants, lifecycle, audit and exchange history. Redis for short-lived coordination.
- **Testing** — Yarn, collocated Vitest tests, independent database transactions, controlled clocks, provider validation and staged load trials.
- **Performance** — 9,000 users per 40-minute cycle, 100 per page, bursts of 25 requests/s, limit 50/s/token, 1,000-member atomic changes. Suspension median under 5 seconds and p99 under 60 seconds. End interactive access within 60 seconds. Apply mappings within one minute and display probes within one second.
- **Constraints** — Direct domain overlap only, local privilege assignments, 30-day redacted history, reusable seven-day onboarding, 14-day integration exception. No outbound sync, JIT redesign, billing organization or new general authentication mode.

## Constitution Check

Before research, pass. The checked-in constitution is an unratified placeholder with no active gates. Apply AGENTS.md for strict types, contextual writes, policies, validated routes, transaction safety, tests and Yarn tooling. The user explicitly permits Spec Kit Markdown.

After design, pass. The design reuses existing services, separates bearer and session authority, scopes each lookup and defers external effects until commit. No constitution exceptions or unresolved design choices.

## Project Structure

### Documentation

- [Research](research.md) records decisions, alternatives and deployment dependencies.
- [Data model](data-model.md) defines constraints and transitions.
- [SCIM](contracts/scim.md) and [settings and authentication](contracts/management.md) define public interfaces.
- [Quickstart](quickstart.md) specifies validation after implementation.

### Source code at repository root

| Location | Planned responsibility |
| --- | --- |
| server/env.ts, server/services/web.ts, server/routes/scim/ | Availability, mount before browser routes, bounded parsing, authentication, discovery and resources |
| server/routes/api/directorySync/, server/policies/, server/presenters/ | Management RPCs, abilities, scoped projections |
| server/models/, server/migrations/, server/commands/ | Sequelize persistence and transaction orchestration, userProvisioner and groupsSyncer ownership guards |
| server/middlewares/authentication.ts, server/routes/auth/, server/routes/oauth/, server/collaboration/ | Session issuance, suspension enforcement and credential lifetime |
| server/queues/processors/, server/queues/tasks/, server/services/cron.ts, server/emails/ | Revocation events, effects, mapping reconciliation, reminders and retention |
| shared/types/, app/stores/, app/scenes/Settings/, app/components/ | Typed DTOs, MobX state, lazy settings route, Authentication.tsx, Users.tsx, Groups.tsx, GroupMembers.tsx and profile |

## Delivery design

### Connection and delegation (FR-001–005)

Generate additive migrations with Yarn Sequelize CLI. Deploy compatible readers and workers before enabling writes. Resolve rollout centrally as described in research. Keep management policy independent of general team update ability. Recheck grant and connection version under lock for mutations. Disable fences queued provisioning by epoch and serializes with writes. Retain committed offboarding obligations. Warn admins that removing delegation cannot recall copied tokens and offer rotation. Use translated accessible controls and clear privileged store data on denial or workspace switch.

### Atomic provisioning (FR-006–012, FR-016–017)

Parse and normalize at the router, then dispatch typed commands. Derive candidate teams from the token team and one direct TeamDomain self-join. Within a serializable transaction lock involved teams in UUID order, recheck domain membership and connection state, then lock affected users and groups in stable order with NO_KEY_UPDATE scoped to target models. Match the pre-change address before any writes. Retry serialization failures and re-read unique races with bounded attempts. Reject conflicting identities and last-admin loss across the entire set. Creation links locally only. Apply subsequent profile and lifecycle deltas to all exact matches. Keep directory IDs, group edges and roles local. Reload final projections in transaction and send only after commit.

Use contextual GroupUser additions and per-instance removals including grants on deletion. Preserve policy invalidation and event processing. Compute affected roles from final membership in set queries and save changed instances with hooks. Guard local RPC, email confirmation, profile, group, role and sign-in writes at shared mutation boundaries. Version mapping edits and enqueue immediate reconciliation after commit with a recovery scan every ten seconds. Process bounded batches under the current epoch and version, recompute from live edges and mark applied only after completion. Alert on lag before 60 seconds.

### Lifecycle and handover (FR-013–015)

Rotate user session secrets on suspension and increment link generation on suspension or address change. Emit contextual users.suspend events for both live processors and revalidate active sessions on reconnect and at least every 30 seconds as fallback. Preserve documents and memberships. Capture API keys and OAuthAuthentication records under lock. Enforce handover state on each key, access-token and refresh path, excluding interactive sessions, new grants and independent suspensions. Lock item and credential together on transfer and expiry. Send daily outstanding summaries to current admins. Preserve existing explicit revocation.

Use transactional effect records and nonfatal afterCommit scheduling with retry scans. Recheck source revision, current recipient and active state before sending welcome or “Your Outline sign-in email changed” from the workspace sender. Use existing avatar import for photo URLs, reject unsafe sources and bound streamed bytes. Ignore stale results. Coalesce duplicate mutation effects.

### Diagnostics and release (FR-018–020, SC-001–006)

Capture bounded original inputs before schema stripping. Recursively sanitize keys, serialized values, URLs and embedded secrets before any logging or storage. Attach finish and close handlers once, persist attributable exchanges immediately and notify settings for refresh. Record method, sanitized path, status, duration and available team for all requests including anonymous failures. Track insertion failures. Emit Directory sync audit events with SCIM source and connection ID for user and group mutations, human actor for token and rule edits. Measure provider/status volume, latency histograms, cache hits and receipt-to-suspension duration without identity labels.

Gate pilot and GA on quickstart results and authoritative domain and entitlement review. Track connected eligible teams over 100 members against 30% within 90 days of GA. Compare offboarding tickets in the first full quarter with the preceding quarter for a 60% reduction. On rollback disable ingress, fence pending work and keep deadline enforcement, redaction and cleanup running. Preserve existing account states and additive schema until obligations expire.
