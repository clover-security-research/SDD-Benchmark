# Research

## Exchange and client compatibility

- **Decision** — Use RFC 8693 form semantics on a dedicated Grafana endpoint, with explicit extensions for account UID and requested lifetime. Use the existing Bearer inputs in downstream clients.
- **Rationale** — This fits workload-issued OIDC tokens and gives client maintainers one contract. Repeat exchange with a fresh subject token before expiry. [RFC 8693](https://www.rfc-editor.org/rfc/rfc8693.html)
- **Alternatives considered** — A JSON-only endpoint would diverge from standard token exchange clients. A refresh token would introduce another credential lifecycle.

## Issuer verification and egress

- **Decision** — Reuse the repository's go-jose dependency and JWT verification patterns in `pkg/services/auth/jwt`, with a separate workload verifier and restricted HTTP transport. Resolve the issuer against stored candidates before network activity. Require operator-approved HTTPS destinations for discovery and keys, including each redirect and the address actually dialed. Use approval for specific private destinations and normal TLS verification. Support public-only pasted JWKS on Kubernetes policies.
- **Rationale** — Service account managers need configurable trust without controlling Grafana's outbound network access. Bound HTTP time, redirects, response size and cache entries. Coalesce refreshes and apply a 30-second minimum interval per issuer for unknown-key fetches. Key pasted material by policy revision.
- **Alternatives considered** — The global JWT login configuration cannot represent per-account trust. A shared unrestricted HTTP client would violate the issuer egress requirements.

## Selection, diagnostics and role expressions

- **Decision** — Match exact issuer and audience, then all conditions, and sort matching policies by condition count descending, update time descending and UID ascending. Use full-string case-sensitive glob matching with `github.com/gobwas/glob`, exact JSON string equality and scalar membership in configured string lists. Use `util.SearchJSONForStringAttr` semantics from `pkg/services/authn/clients/jwt.go` for JMESPath role expressions with explicit type checking. Once a policy wins, fail on role errors without falling through.
- **Rationale** — Deterministic selection lets the same repository express PR and main rules. Use an independently configured exact subject binding within the account for pipeline diagnostics, with issuer and audience verified and attribution unique. An account target alone proves no entitlement. Multiple possible diagnostic matches yield a generic failure.
- **Alternatives considered** — Ranking partial matches could disclose private policies. Trying additional policies on mapping failure would obscure configuration errors.

## Signed identity and authorization

- **Decision** — Use a purpose-bound signed payload with the `glwi_` discriminator and an installation-scoped key set shared by replicas, reusing `pkg/services/signingkeys` where its lifecycle supports the required retention. Integrate at the service-account Bearer path. Resolve account state with the ordinary identity lookup budget. Enforce the intersection of current account authority and the issued role's permissions before projecting into legacy roles and RBAC.
- **Rationale** — A signed role travels with the workload credential across replicas. Updating only the basic role would leave account-specific grants and other identity paths able to exceed the ceiling. Do not use an unbounded union of existing grants or a permission cache keyed solely by account ID.
- **Alternatives considered** — Per-token database storage and introspection would add issuance state and a request-path lookup. Embedding an authority snapshot alone could preserve privileges after the account loses them.

## Persistence and replicas

- **Decision** — Store policies, org settings and history in SQL through the service account service. Serialize policy-count checks and issuance finalization against current policy, account and org state. Use existing deployment shared infrastructure for distributed limit accounting where available, with a SQL atomic fixed-window counter as the portable backend. Charge verified issuer and subject globally across accounts, and enforce cheap ingress and body limits before verification.
- **Rationale** — SQL provides a common authority across Grafana-supported databases. Serialize final issuance and disabling against the same authoritative rows so a completed disable blocks subsequent issuance. Key caches can remain process-local with refresh coalescing on each replica and coordinated per-issuer refresh across replicas via shared cache or SQL lease.
- **Alternatives considered** — Persisting only policies in local config would prevent delegated editing. Per-process rate limits would multiply the configured allowance in HA.

The existing Bearer client in `pkg/services/authn/clients/api_key.go` sets org and requests identity and permission sync. The workload client should reject invalid or duplicate explicit org headers before hydration. The `user_sync.go` hook replaces the basic role during hydration. Clamp it afterward and before RBAC and downstream access claims are built. Apply action-and-scope intersection after the normal permission lookup. Fold the effective-role catalog into that existing read where necessary so cold-cache requests also meet the read budget.
