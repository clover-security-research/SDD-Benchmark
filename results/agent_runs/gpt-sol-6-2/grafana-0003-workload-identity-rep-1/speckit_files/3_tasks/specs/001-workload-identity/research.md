# Research — Workload Identity

## Service boundaries and authorization

**Decision.** Add a workload identity service beside service-account management, a dedicated prefix-aware authn client, scoped management handlers under the existing service-account API, and a public exchange route. Use the existing service-account UID resolver and scoped read and permissions-write RBAC, and apply org-admin authorization to the organization control.

**Rationale.** `pkg/services/serviceaccounts/api/api.go` already resolves account scopes and separates read from write. Use ActionPermissionsWrite for management and checks because ActionWrite is also granted to Edit. `pkg/services/authn/clients/api_key.go` supplies the static credential compatibility baseline for token extraction, org binding, identity and request hooks.

**Alternatives considered.** Persisting each issued credential as an API key introduces request lookups and pollutes the Tokens view. Adding workload verification to human JWT sign-in couples unrelated issuer configurations and identity semantics.

## Verification and trust

**Decision.** Use the repository's go-jose v4 dependency for external JWT verification and the existing JWT role-expression evaluator (`util.SearchJSONForStringAttr`). Compile claim matchers on policy validation. Bind each verification result to its exact issuer and verification source. Treat discovery URLs and discovered key endpoints as untrusted inputs subject to operator-controlled outbound validation, including redirects and actual connection destinations.

**Rationale.** `pkg/services/auth/jwt` provides JOSE patterns and `pkg/services/authn/clients/jwt.go` defines the role-expression syntax. Dedicated discovery state permits issuer-level cache expiry, refresh coalescing and per-policy pasted keys without altering human sign-in. Only configured issuers may cause outbound work.

**Alternatives considered.** Sharing human JWT auth configuration cannot represent multiple org-scoped policies. Globally sharing supplied keys by issuer would broaden policy trust. Fetching on every exchange would undermine availability and the refresh bound.

## Issuance and permission enforcement

**Decision.** Issue a purpose-bound signed Grafana token using ES256 and the repository’s signing-key infrastructure. Publish workload keys across replicas before issue and verify locally with a background-refreshed workload-only key ring and retain retiring verification keys for the maximum lifetime of credentials signed by them. Resolve account authority during exchange and reconstruct an org-scoped service-account principal at authentication. Enforce mapped roles on actual authorization decisions by intersecting the service account's allowed actions and scopes with the lower role's entitlement ceiling. Use an immutable issuance snapshot for any authorization inputs that would otherwise require a new request-path lookup.

**Rationale.** `pkg/services/signingkeys` provides persisted signing-key infrastructure. A role string by itself does not constrain preloaded permissions or resource-level grants. A dedicated verifier allows distinct purpose, issuer, audience, expiry and org checks. Issued credentials survive issuance controls being disabled.

**Alternatives considered.** A process-local signing secret would break across replicas and restarts. Re-fetching account or policy state on every use violates FR-010. A role-only identity risks either retaining higher privileges or granting permissions the account never held.

## Storage, concurrency and operations

**Decision.** Store policies, org settings and sanitized history through Grafana SQL migrations and sqlstore. Serialize policy-limit checks per account. Use a shared atomic issuer/subject limiter across replicas with bounded retention, keyed only after signature and validity checks establish the subject. Bound pre-verification work separately using existing HTTP admission facilities. Use shared refresh coordination where replicas share a cache, so unknown-key traffic obeys the issuer-wide cadence. Fail issuance closed when its authoritative controls are unavailable.

**Rationale.** Concurrent workers must enforce the same caps and state. History must remain bounded and usable even when automatic pruning falls behind. Authentication remains independent of SQL writes for exchanges and history.

**Alternatives considered.** Replica-local limiter buckets change the effective limit with deployment size. Writing raw claims or credential values for troubleshooting creates a reusable secret store. Using unverified subject claims for the contractual limiter lets callers exhaust another subject's budget.

## Client and rollout scope

**Decision.** Build the management experience within Grafana's existing React service-account pages. Define a standard form-encoded OAuth token exchange contract and validate it through a deterministic local OIDC fixture, Terraform with ephemeral provider credentials, and the named hosted and projected-token integrations. Treat long-running client renewal as a pinned integration acceptance check, with client changes tracked by the respective maintainers where required.

**Rationale.** The Grafana checkout owns issuance and bearer authentication. The protocol gives clients a common integration point while preserving native provider credential paths. Local fixtures provide repeatable failure and key-rotation coverage. Hosted trials establish compatibility against real provider claims.

**Alternatives considered.** Bundling a new token broker adds deployment and trust dependencies. An exclusively hosted test suite would be unsuitable for routine merge checks.
