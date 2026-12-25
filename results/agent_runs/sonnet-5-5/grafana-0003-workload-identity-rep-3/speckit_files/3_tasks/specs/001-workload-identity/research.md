# Phase 0 Research: Workload Identity

The spec left only the revocation mechanism to planning. The other items are design choices, recorded here as decisions. The constitution is an unfilled template, so repo conventions (AGENTS.md) were the guide.

## D1. Token format and verification
- **Decision**: `glwi_`-prefixed compact JWT, signed with the instance's existing signing keys (`pkg/services/signingkeys`). Claims are `iss`, `sub` (SA), `org`, `role`, `policy`, `jti`, `iat`/`exp`, and attribution claims (e.g. repository, ref, actor). A new `authn.Client` verifies it locally.
- **Rationale**: Stateless verification means no DB read per request (FR-018, SC-004). Reusing signing keys avoids a new key store and keeps HA instances consistent.
- **Alternatives**: opaque tokens stored in the DB (rejected, because they need a per-request lookup); a separate HMAC secret (rejected, because it needs distribution and rotation).

## D2. Revocation within 60 s without per-request DB reads (resolves the spec's open item)
- **Decision**: Each token carries `sa`/`policy` identifiers plus the SA's and policy's `revision` counter. An in-memory "revocation cache" holds `(saID → minValidRevision)` and `(policyID → …)`, plus org/instance disable flags. A background loop refreshes it every 15 s from one cheap batched query on the DB. The query selects only entities whose revision or disabled state changed since the last poll, and falls back to a full snapshot after a restart. Disable and delete actions also write into the local cache immediately. Because tokens live in cache semantics for at most 15 s of lag plus the poll cost, the 60 s bound holds with margin.
- **Rationale**: One periodic query per instance, not per request. Works across HA replicas, because the DB is the shared source of truth.
- **Alternatives**: a per-request DB check (violates FR-018); only short-token TTLs (violates FR-019 and the 12 h cap); a pub/sub broadcast (Grafana has no universal bus in OSS).

## D3. Policy evaluation
- **Decision**: Parse the token unverified only to read `iss` and `aud`. Look up enabled policies by issuer through an issuer index. Verify the signature using that issuer's keys, then evaluate policies. Specificity is the condition count, with ties going to the most recently updated policy. If matches span more than one SA, the exchange fails as ambiguous (FR-009). Conditions use `equals`, `glob` and `in`. The glob implementation is the repo's existing glob library, with no regexp, to avoid ReDoS.
- **Rationale**: Matches the spec exactly. Unknown issuers return early and make no outbound request (FR-013).

## D4. SSRF protection
- **Decision**: A dedicated `http.Client` whose `net.Dialer.Control` function rejects loopback, link-local (including 169.254.169.254), private, unspecified and multicast addresses after DNS resolution, so it is safe against rebinding. The check is bypassed only for hosts or CIDRs in `[workload_identity] allowed_issuer_hosts` / `allowed_issuer_networks`. Redirects are limited to 3 and must stay on the issuer host. `jwks_uri` must share the host of the issuer, unless allowlisted. Limits: 5 s timeout and 1 MiB body. Check issuer uses the same client and returns only status plus a sanitized excerpt of at most 200 characters.
- **Alternatives**: reusing the plugin proxy or datasource HTTP client (rejected, because it has no per-address deny rules); validating by hostname string only (rejected, because DNS rebinding bypasses it).

## D5. Key caching
- **Decision**: Per-issuer cache (default TTL 15 min). An unknown `kid` triggers a refresh, guarded by a per-issuer minimum interval of 30 s, only when the issuer has an enabled policy. Concurrent refreshes are coalesced with singleflight. Pasted key sets are parsed at save time and never fetched.
- **Rationale**: Meets FR-013 and SC-009.

## D6. Role mapping
- **Decision**: Reuse the JWT login role-attribute-path evaluation (JMESPath over claims). The result is validated to be Viewer, Editor or Admin and capped to the SA's own role (FR-017). Expressions are compiled and test-evaluated at save time. A non-empty result that is not a known role is an error. An empty result falls back to the SA role.
- **Rationale**: Same syntax as FR-006 requires; no new expression language.

## D7. Unauthenticated endpoint hardening and disclosure (FR-016, 021, 023)
- **Decision**:
  - The cheap rejections happen first: body size cap, then issuer lookup, then signature verification.
  - Rate limiting is two-level. A global per-IP limiter runs before verification, and the per-(issuer, `sub`) limiter (default 600/min) runs after.
  - Diagnostics follow FR-021: unverified tokens get only the generic signature/expiry message.
  - History rows are written only for verified tokens with an identifiable SA/policy. Other failures go to logs and metrics only.
  - The stored token has its signature segment stripped.
  - Pruning runs every 10 minutes via a background service (using the serverlock pattern for HA).
- **Alternatives**: store all failures (rejected, because attackers could evict real history).

## D8. Permissions
- **Decision**: Add `serviceaccounts.trustpolicies:read` and `:write`, scoped by `serviceaccounts:id:*`. They are granted by default alongside the existing view and admin SA roles. This includes the SA-scoped Admin permission, so non-org-admin managers can manage policies. Policy create/update checks the SA's role against the mapping cap (D6), not the caller's role.

## D9. Per-org switch and gating
- **Decision**: The `workloadIdentity` toggle and `[workload_identity] enabled` (default false) gate everything. The per-org off switch is stored as an org-level key/value in the existing org preferences or settings store. A migration is not needed beyond a defaults row.
- **Alternatives**: a new org table (rejected as over-engineering).

## D10. Metrics, logs, audit
- **Decision**: Counters and histograms registered through the standard `prometheus.Registerer` injected in the service:
  - `grafana_workload_identity_exchanges_total{issuer_kind,outcome}`
  - `grafana_workload_identity_exchange_duration_seconds{issuer_kind}`
  - `grafana_workload_identity_issuer_fetch_errors_total{issuer_kind}`
  - `grafana_workload_identity_tokens_issued_total{role}`

  Labels are enums only: never issuer URLs or subjects. Structured logs on every exchange. The authn client puts attribution claims in the request log context. Enterprise audit uses the existing audit hooks, with OSS no-ops.

## D11. Feature toggle and configuration
- **Decision**: Add `workloadIdentity` (stage: experimental, then preview) in `pkg/services/featuremgmt/registry.go`. Run `make gen-feature-toggles`. Settings live in `pkg/setting/setting_workload_identity.go` and `conf/defaults.ini`. See [contracts/configuration.md](./contracts/configuration.md).

## D12. Testing strategy
- Unit tests, table-driven: evaluation, role cap, glob, ambiguity, FR-021 disclosure matrix.
- SSRF dialer tests against loopback, link-local and rebinding fakes.
- `synctest` for cache TTLs, refresh limiting, revocation lag and rate limits.
- `TestIntegration*` for the store and pruning on the SQL matrix.
- An authn-client test for org-header mismatch, expiry and revocation.
- Frontend: RTL tests for the editor, presets and the validation shown by Check policy.

## D13. Delivery slicing
1. Backend: settings, toggle, migrations, store, service, authn client, endpoints, RBAC and metrics.
2. Frontend: policy editor and Exchanges tab. Docs follow separately.
