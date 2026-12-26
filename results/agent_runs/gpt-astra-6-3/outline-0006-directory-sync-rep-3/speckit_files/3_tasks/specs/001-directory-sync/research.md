# Phase 0 decisions

## Availability and authority

**Decision.** Use server/env.ts and its isCloudHosted distinction. On cloud, resolve directorySync from trusted deployment metadata keyed by immutable Team IDs for Halvorsen, Arcadia and Pinecrest from 2027-03-15 UTC. From 2027-06-01 UTC include Business and Enterprise entitlements. Keep pilot access. Fail closed on missing metadata. On self-hosted 1.16 default SCIM_ENABLED to true. Expose effective availability via policies.

**Rationale.** This checkout lacks a directorySync resolver. Cloud operations must supply the pilot IDs and authoritative plan feed before rollout. Display names can change. Treat direct TeamDomain rows as trusted per spec, with ownership review before enabling cloud propagation. TeamDomain validation alone does not prove ownership.

**Alternatives considered.** Client flags cannot protect APIs. Transitive domain traversal exceeds company scope.

## Identity and concurrency

**Decision.** Use an independent Koa mount following server/services/web.ts and separate connection links. Reuse User.findByEmail equality semantics, GroupUser edges and User instance hooks. Keep last-active-admin safeguards and return atomic conflict on violation. Preserve the current local identity when linking. Only newly created active accounts and restored accounts receive welcomes.

**Rationale.** ExternalGroup requires AuthenticationProvider. server/commands/groupsSyncer.ts runs at login. server/commands/userProvisioner.ts can overwrite linked profile values. Guard both commands and retain verified SSO binding. Serialize overlapping writes with transaction locks. Measure contention before widening concurrency.

**Alternatives considered.** Reusing login sync delays changes. Bulk User updates skip role and collection side effects. A shared response cache risks stale cross-team results. Cache only immutable discovery documents and parsed filter shapes without values, measure their hits separately and read resources from primary PostgreSQL.

## Lifecycle

**Decision.** Use a dedicated purpose-bound signed welcome token with per-user generation. Preserve users.suspend events for WebsocketsProcessor and CollaborationAuthorizationProcessor. Adapt UserSuspendedProcessor to skip only captured directory handovers. Require a live authorization intersection for transfers. Reject a transfer when containment cannot be enforced.

**Rationale.** User.getEmailSigninToken follows general login semantics. Directory mail needs reuse, independent expiry and revocation. Existing OAuth cleanup conflicts with the grace period. Treat reactivation as restoring interactive access only, leaving original credential deadlines intact.

**Alternatives considered.** Global SSO exceptions broaden sign-in. A delayed cleanup job alone cannot enforce the exact cutoff.

## Operations

**Decision.** Store sanitized exchanges in PostgreSQL after response completion. Use Redis.ephemeralClient for distributed rate limits and existing queues for durable follow-up work with database recovery scans. Use the same filtered query and presenter for display and download.

**Rationale.** A queued log alone may miss the one-second target. A process-local limiter multiplies capacity across workers. Retain only redacted payloads even on error paths.

**Alternatives considered.** Separate search infrastructure adds deployment cost. Raw debug logs expose bearer and sign-in material.
