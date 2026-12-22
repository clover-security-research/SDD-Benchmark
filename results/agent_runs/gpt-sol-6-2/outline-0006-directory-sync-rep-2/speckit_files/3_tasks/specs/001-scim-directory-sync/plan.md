# Implementation Plan — Directory Sync (SCIM 2.0)

**Spec Kit branch** — `001-scim-directory-sync` (detached Git checkout at `a172a1775`)  
**Date** — 2026-12-09  
**Input** — [Feature specification](spec.md)

## Summary

Add workspace-scoped inbound SCIM provisioning, delegated Directory Sync settings, pre-SSO welcome sign-in, and coordinated offboarding across explicitly linked workspaces. Keep account and membership changes in PostgreSQL transactions. Use Outline’s Redis, queue, policy, and session infrastructure for rate limits, diagnostics, deferred work and access revocation.

## Technical Context

- **Language and dependencies** — Repository-pinned Node and Yarn, strict TypeScript, Koa, Sequelize, React, MobX and styled-components. No new service or runtime package required by the design.
- **Storage** — PostgreSQL owns configuration, identities, grants, membership and log retention. Redis ephemeral client handles request limiter, bounded list cache and relevant request-path coordination. Existing worker and cron services drain deferred work and purge logs.
- **Testing** — Collocated Vitest suites backed by PostgreSQL and Redis. Provider fixture coverage, settings tests, integration tests for independent transactions and multi-process access, plus sandbox validation.
- **Target and scope** — Cloud and self-hosted Outline 1.16. Okta, Entra ID, JumpCloud, OneLogin and generic.
- **Performance and constraints** — 50 requests per second per connection, 1,000-member atomic updates, 9,000 users per lookup cycle within 40 minutes, one-second test-log visibility, 60-second mapping and revocation targets, and 30-day diagnostic retention.

## Constitution Check

Before research, the constitution contained template placeholders only. Apply the repository guidance as the operative engineering gate. Keep the existing framework, use transactional commands and validated thin routes, control permissions in policies, schedule after commit, and use collocated regression coverage. Treat the requested Spec Kit plan artifacts as the documentation scope for this step.

After design, the same gates pass. SCIM transport is isolated from app authentication, business writes use existing Outline models and memberships, settings use APP auth and narrow permissions, and durable state and external side effects have distinct ownership. No constitution exceptions are needed.

## Project Structure

| Area | Planned responsibility |
|---|---|
| `server/services/web.ts`, proposed `server/routes/scim/` | Mount SCIM transport, normalize provider inputs, validate and present protocol data |
| `server/routes/api/`, `server/routes/auth/`, `server/policies/` | Workspace management RPCs, delegated authorization, email grant redemption |
| `server/commands/`, `server/models/`, `server/migrations/` | Identity resolution, transactions, role and membership rules, schema and indexes |
| `server/utils/authentication.ts`, `server/collaboration/`, `server/services/` | Session creation and access revocation across live entry points |
| `server/logging/`, `server/queues/`, `server/emails/` | Redaction, diagnostic writer and retention, deferred processing and workspace mail |
| `app/scenes/Settings/`, `app/routes/`, `app/stores/`, `shared/` | Directory settings, member and group management locks, shared validation types |

## Implementation design

1. **Configuration and access (FR-001–003, FR-015)**. Add entitlement and operator gates at transport, management and worker entry points. Implement admin-only toggle and delegation and pair approvals. Give active managers scoped abilities for provider presets, tokens, mappings, overview and diagnostics. Return the raw token once. Serialize disablement against writes and invalidate both tokens and all outstanding grants immediately. Keep existing group relationships and account states.
2. **SCIM transport and performance (FR-004–006, FR-012, FR-014)**. Normalize the four provider quirks in transport, discard passwords, and keep explicit schemas and errors. Use deterministic paging with indexed case-insensitive equality, cache only after authentication, and require a committed revision match for reuse. Keep by-ID reads on committed database state. Recheck revisions across affected workspaces and approvals for linked lookups.
3. **Users, groups and roles (FR-005, FR-007–008, FR-010–012)**. Link or provision with normalized email and workspace-local external IDs. Use transactional bulk membership diffs against existing GroupUser rows and preserve suspended members. Apply explicit role, highest mapped role, then default. Serialize last-admin checks with competing local demotions and suspensions. Deactivation overrides that guard. Enforce edit restrictions on the server across local write entry points and reflect them in settings. For remote aliases, apply profile and lifecycle changes within the authorized identity only and route role writes to the connected account.
4. **Welcome and revocation (FR-009–011, FR-014)**. Store one current expiring redemption grant per recipient, send only after commit, and redeem into the normal workspace session. Invalidate grants on email changes, suspension and disablement. Immediately mark suspension authoritative, rotate session signing material, revoke API and OAuth credentials, and invalidate open collaboration and notification sockets across instances. Reactivation leaves credentials revoked and preserves independent manual suspensions.
5. **Operations (FR-002, FR-013, FR-016)**. Capture sanitized attributed diagnostics asynchronously and expose a shared filter for screen and JSON export. Record audit actor and connection separately. Emit provider-level status and latency, revocation timing and cache reuse without identity labels. Use bounded, monitored retry for log persistence and expiry. Validate all named provider setup guides before GA. Track adoption and support-ticket outcomes separately through rollout reporting.

## Phase 0 and Phase 1 outputs

- [Research decisions](research.md)
- [Data model](data-model.md)
- [SCIM and settings contracts](contracts/directory-sync.md)
- [Validation guide](quickstart.md)
