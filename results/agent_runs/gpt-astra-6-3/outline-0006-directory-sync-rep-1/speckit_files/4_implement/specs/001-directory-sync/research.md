# Phase 0 decisions

## Protocol and tenancy

**Decision.** Mount a dedicated Koa router before the web fallback. Reuse validation and transactional commands with SCIM-specific parsing and presenters. Authenticate by indexed digest of the opaque token on every request. Read the primary database for resource searches. Cache only immutable discovery representations keyed by schema version and projection.

**Rationale.** Outline RPC envelopes and interactive authentication differ from SCIM. A live connection check handles immediate disable and avoids stale authorization. Indexed equality and deterministic pagination avoid tenant-sensitive result caching.

**Alternatives considered.** A separate service would split transactions. A short search TTL could still return a removed grant.

## Identity and ownership

**Decision.** Associate User by local UUID and exact folded email through a separate directory binding. Use reciprocal directed Team approvals plus a current TeamDomain intersection. Recheck both under lock. Choose ascending Team UUID for fallback. Only a local assignment creates a binding. Keep manual suspension independent. Reject changes that would remove the last active admin with a conflict and recovery guidance.

**Rationale.** User.beforeUpdate logic protects admin continuity. userProvisioner and groupsSyncer are sign-in paths with different side effects. ExternalGroup currently requires AuthenticationProvider, so allow a directory connection as an exclusive alternate source.

**Alternatives considered.** Domain-only linking lacks consent. A synthetic login provider could expose a new authentication method. Name matching could capture unrelated local groups.

## Access and delivery

**Decision.** Persist effective User roles through existing hooks. Serialize rule writes and apply a versioned, retryable reconciliation job. Rotate User.jwtSecret for personal sessions. Add a separate purpose-bound seven-day signed grant with a revocable generation, minted at delivery against committed state. Preserve only individually recorded ApiKey and OAuthAuthentication grants.

**Rationale.** The blanket suspension check in server/middlewares/authentication.ts needs a narrow exception. A time check on every use survives worker delays. Existing one-use login policies cannot support two devices.

**Alternatives considered.** A general suspension bypass admits personal access. Cron-only expiry leaves a window. Queuing raw links retains credentials.

## Operations and rollout

**Decision.** Use server-owned UTC dates and configured immutable pilot team IDs, existing cloud entitlement input via a deployment adapter, and a default-on self-host switch. Fail closed for unknown cloud eligibility. Use independent sanitized PostgreSQL history with a bounded request size large enough for 1,000 members and streamed exports.

**Rationale.** Tenant names can change. Raw application logs cannot safely serve workspace queries. Use lossless parsed JSON for accepted payloads, redacted markers for malformed or oversized bodies where safe parsing fails.

**Alternatives considered.** Client-only gating misses provider calls. Retaining raw bytes risks secret disclosure. Pilot IDs and provider test credentials are deployment inputs.
