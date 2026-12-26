# Phase 0 research

## Compatibility and authorization

**Decision** — Keep the existing API and server aliases. Add explicit organization routes, derive organization from the authenticated context and apply a second resource check in the service. Reuse fixed role registration in supportbundlesimpl/models.go and audit its callers for identical grants.

**Rationale** — Current api.go checks actions alone and starts work with a background context. Persist actor and scope before dispatch. Separate instance eligibility from organization grants so server_admin_only continues to protect the legacy API.

**Alternatives considered** — Inferring scope from role breaks dual-role administrators. Filtering in React leaves direct downloads unprotected.

## Storage and one-time disclosure

**Decision** — Use Grafana SQL migrations and transactions for new records, chunked payloads and leases. Read existing org-zero supportbundle KV entries as instance records by UID, preserve supportbundlestats and use the existing deletion path for legacy bytes. Limit legacy archives to authorized download because prior sanitization and encryption status are uncertain.

**Rationale** — store.go serializes TarBytes with metadata and uses a local mutex. service.go cleans daily. Neither provides atomic cross-node link limits or timely denial. Evaluate deadlines on every access. For unattended success, insert a grant with a random digest and delivery pending. On the applying actor’s first authenticated status-card claim, atomically rotate to the digest of a fresh 32-byte token and return that token once. Preserve original expiry and slot. No usable URL exists before claim.

**Alternatives considered** — Sticky sessions lose secrets on failover. Encrypted token storage conflicts with digest-only retention. External queues add an operational dependency.

## Evidence collection

**Decision** — Extend the single-file CollectorFunc boundary with a scoped multi-file adapter, retaining existing registrations. Instrument normal health calls through context-bound HTTP transport wrappers and Go httptrace. Require plugin-side support for exchanges outside Grafana’s process. Mark opaque checks incomplete and gate full coverage on plugin integration. Use a bounded formatted log sink with structured organization attribution before formatting.

**Rationale** — An outer RPC timer cannot observe plugin HTTP traffic. Disk tailing misses console deployments. Apply one sanitization policy before service_bundle.go compression and age encryption.

**Alternatives considered** — Synthetic GETs misrepresent plugin health. Global traffic interception risks mixing tenants. Post-download filtering exposes raw evidence.

## Trust and runtime

**Decision** — Use Go crypto/ed25519 and a reviewed RFC 8785 implementation such as cyberphone/json-canonicalization’s Go package pinned after dependency review. Reject duplicate fields and invalid Unicode before canonicalization. Verify against published vectors. Obtain the authenticated Labs key from release owners before enabling the feature. Fail closed without it for Labs recipes.

**Rationale** — Ordinary JSON marshaling differs in number formatting and key ordering. Existing age recipients are encryption keys. SQL-backed timed commands fit the service Run loop and permit recovery without a broker.

**Alternatives considered** — Custom canonicalization adds interoperability risk. Per-process timers alone miss other replicas.

## UI and validation

**Decision** — Keep legacy Redux actions when disabled. Use feature-local RTK Query for enabled metadata, Grafana Page, UI controls, translations and permission checks. Use direct uncached requests for secrets. Exercise SQL races with independent service instances and browser behavior with Testing Library and Playwright.

**Rationale** — Existing SupportBundles.tsx polls pending rows. Keying by scope, organization and UID prevents stale views after switching. Clear caches on identity changes.

**Alternatives considered** — A separate app duplicates routing and navigation. Redux persistence would expose one-time URLs.
