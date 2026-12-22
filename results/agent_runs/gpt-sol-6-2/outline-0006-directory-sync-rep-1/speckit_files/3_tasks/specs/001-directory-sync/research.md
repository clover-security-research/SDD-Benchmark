# Directory Sync Research

## Protocol and provider compatibility

- **Decision** — Use a dedicated Koa router and typed normalization for SCIM discovery, resource operations, filters, projections and provider variations. Bound request bytes as consumed and cap page size at a proposed 100. Keep protocol parsing separate from workspace mutations.
- **Rationale** — The provider wire contract and bearer identity differ from Outline RPC. A small allowlisted filter grammar supports indexed queries and stable results. Apply provider compatibility before schema validation, then apply the same transaction invariants to each provider. [RFC 7643](https://www.rfc-editor.org/rfc/rfc7643.html) · [RFC 7644](https://www.rfc-editor.org/rfc/rfc7644.html)
- **Alternatives considered** — RPC envelopes and a general filter-to-SQL translator would widen the interface and validation surface.

## Consistency, storage and locking

- **Decision** — Use indexed primary-database reads and small transactional writes. Serialize write and authorization-sensitive configuration changes using affected team locks in stable UUID order, then lock affected records in a documented order. Revalidate the target set and current permissions after locks. Use canonical account and group IDs and database uniqueness constraints.
- **Rationale** — Local and propagated writes become visible together. The shared team concurrency boundary also covers existing admin demotion, suspension and deletion paths where they can invalidate the last-active-admin invariant. Short lock lifetimes require remote calls and optional delivery to run after commit.
- **Alternatives considered** — Read-through caches or eventual fan-out require invalidation across both connections and workspaces. Start with indexed queries and verify against SC-003.

## Eligibility, authority and identity

- **Decision** — One connection per workspace. Evaluate cloud rollout and entitlement on the server. Self-hosted uses a validated `SCIM_ENABLED` setting defaulting to available in 1.16. Require explicit admin approval from both sides of a link and explicit identity association. Existing email matching applies inside the connected workspace only. Privileged mode is admin-only and requires affected workspace admin approval for changes propagated to admin accounts.
- **Rationale** — Connection ownership and workspace consent are independent from email address similarity. Credential digests and authority changes remain transactionally revocable. Use a high-entropy token with an indexed SHA-256 digest from Node crypto, and authoritative enabled, expiry and delegation checks on every request. The connection is the Redis counter key across rotations.
- **Alternatives considered** — Domain-based propagation and self-contained bearer JWTs complicate isolation and immediate revocation.

## Lifecycle and credentials

- **Decision** — Represent directory holds per identity/connection source alongside independent suspension. When any hold applies, deny sign-in and existing authentication, revoke durable API and OAuth credentials and invalidate older browser sessions. Reliably fan out collaboration closure with a bounded periodic recheck as a fallback. Reactivation clears only the issuing source’s hold.
- **Rationale** — Multi-source holds prevent a reactivation from overriding an unrelated source. A PostgreSQL invitation digest consumed in the same transaction as sign-in authorization allows account, email, expiry and suspension to be checked together under locks.
- **Alternatives considered** — Existing reusable sign-in JWTs or relying on WebSocket handshakes alone would leave active sessions or replay risk.

## Group and role reconciliation

- **Decision** — Reuse Outline group and membership records with directory ownership metadata. Calculate affected roles in the write transaction, using batched membership diffs. Queue mapping-version reconciliation after config edits, with a durable pending version for recovery and stale-job rejection. Provider writes use the newest approved configuration for their affected users.
- **Rationale** — Complete membership updates and resultant roles are visible on successful provider responses. Role edits need a last-admin preflight over the target configuration and a concurrency-safe check before application.
- **Alternatives considered** — First-sign-in role updates and deferred group writes would leave pre-provisioned accounts with stale access.

## Diagnostics and operational delivery

- **Decision** — Redact structured headers, paths, queries and bodies before enqueueing capture. Use bounded structured payloads, with an explicit omission marker for unparseable or oversized inputs and a sanitized search index. Use the same indexed filter for list and streaming export, with a fixed upper watermark and 30-day cutoff. Capture attributable errors, including rate limits. Use queued persistence with a priority path and measure visibility under load.
- **Rationale** — Diagnostic persistence stays off the request critical path. Redaction must also cover error details and values reflected in response bodies. Durable application audit events and operational metrics have different retention and payload needs.
- **Alternatives considered** — Persisting full ingress before redaction risks secret retention. Synchronous capture couples provider success to diagnostic availability.

## Repository integration findings

- **Authorization ordering** — Use the existing `users:${teamId}` advisory namespace in `server/models/User.ts`. Normalize competing ordinary role, suspension and deletion paths to acquire it before user row locks. Use targeted NO KEY UPDATE row locks for non-key updates. Preflight final admin counts and apply promotions before demotions. Reject ambiguous legacy email matches and establish a cooperating per-team canonical email write guard across invite, SSO, local edits and SCIM. Add a team and normalized-email lookup index.
- **Access and identity** — Reuse `server/utils/authentication.ts` for normal session creation and `server/commands/userProvisioner.ts` for verified first-SSO linking. Keep the onboarding callback separate from the email auth plugin. Keep effective `User.suspendedAt` for existing readers. Revoke API keys, OAuth authorizations and pending authorization codes transactionally, rotate `jwtSecret`, and serialize exchange and issuance against suspension. Fence the delayed `UserSuspendedProcessor` so it cannot remove credentials created after reactivation. Use `WebsocketsProcessor`, `CollaborationAuthorizationProcessor` and `AuthenticationExtension` for all-node disconnects, with bounded connection-generation rechecks. Fence `UploadUserAvatarTask` by profile generation and reuse existing safe attachment ingestion without authenticating to the photo host on the provider’s behalf.
- **Membership and audit** — Retain directory-managed membership for Guest and suspended users, including across local Guest cleanup. Enforce the existing Guest document/collection access restrictions and verify any effective access expected by the spec. Prevent SSO `groupsSyncer` from overwriting SCIM memberships. Preserve `GroupUser` cache and timestamp hooks and emit standard per-item events with explicit team and Directory Sync actor metadata. Use the normal human actor for control-plane events.
- **Mount and UI** — Mount in `server/services/web.ts` before browser CSRF and catch-all handling. Route SCIM through a protocol-aware anonymous safety limiter in front of token verification and the authenticated Redis limit afterward, accounting for `server/main.ts` middleware order. Use `server/logging/sanitize.ts` and add SCIM-specific PATCH path/value redaction. Register a policy-gated Directory Sync page via `app/hooks/useSettingsConfig.ts` and `app/routes/settings.tsx`. Use immutable workspace IDs for staged tenants and consume the host’s actual plan entitlement source. The checkout’s static `Team.plan` default cannot establish cloud eligibility.
