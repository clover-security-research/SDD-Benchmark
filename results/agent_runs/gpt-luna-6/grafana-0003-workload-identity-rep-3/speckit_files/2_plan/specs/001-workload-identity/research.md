# Research: Workload Identity for Service Accounts

## Decisions

### Service-account API and UI ownership

**Decision**: Add trust-policy, policy-check, issuer-check, and exchange-history operations to the existing service-account API and extend `public/app/features/serviceaccounts/`. Put the anonymous workload exchange on a separate auth-free route. Use service-account read permission for inspection and add a dedicated workload-identity write action to the existing resource Admin action set for policy mutations and checks; use a dedicated organization-admin setting for organization availability.

**Rationale**: `pkg/services/serviceaccounts/api/api.go` registers `/api/serviceaccounts` routes and applies `accesscontrol.Middleware`; resource permission definitions in `pkg/services/accesscontrol/ossaccesscontrol/service_account.go` distinguish Edit from Admin, and the service-account role action set maps Admin-only access. Because FR-019 reserves policy changes and checks for Admin, reusing general `ActionWrite` would be too broad. Add a scoped workload-identity action to the Admin action set, enforce it through the API middleware, and use the Read action for viewing. The existing page is `public/app/features/serviceaccounts/ServiceAccountPage.tsx`.

**Alternatives considered**: Create Kubernetes-style IAM resources under `apps/iam/kinds/` and `pkg/registry/apis/iam/`. That path requires CUE definitions and generated resources and does not match the existing service-account management page. It can be reconsidered if policy management is intentionally moved to the app platform later.

### Workload credential storage and authentication

**Decision**: Give `glwi_` credentials a dedicated hashed credential record and authn client. Persist the service-account ID, organization ID, policy ID, effective role, expiry, and revocation/deletion state with each grant. The authn client must check the record and service-account state on authentication and construct an identity with the grant's effective role. Do not store credentials in `api_key` or expose them in ordinary service-account token APIs.

**Rationale**: Existing service-account tokens are generated with `satokengen` and stored in `api_key` by `pkg/services/serviceaccounts/api/token.go` and `pkg/services/serviceaccounts/database/token_store.go`. `pkg/services/authn/clients/api_key.go` resolves these into an identity from the service-account user, which does not carry a per-token role override. A separate record also preserves FR-017's separation from individually managed `glsa_` tokens.

**Alternatives considered**: Reuse the ordinary API-key table with a marker and filter it out of token lists. This still leaves role selection and auth identity semantics coupled to the existing API-key path and risks ordinary token management exposing workload grants. A signed self-contained token would avoid a DB lookup but would make immediate account/policy invalidation and credential revocation harder.

### OIDC verification, discovery, and key refresh

**Decision**: Verify OIDC JWT signature and `iss`, `aud`, `exp`, and `nbf` before policy matching. Compare `iss` byte-for-byte with the configured issuer string. Use the root module's existing `go-jose/v4` dependency and Grafana's established JWT/JWKS retrieval patterns in `pkg/login/social/connectors/` where they fit; do not introduce another JWT dependency without a demonstrated gap. Cache metadata and keys by exact issuer string for 15 minutes, and coalesce/limit unknown-key refreshes to one per issuer per 30 seconds. Require bounded HTTPS discovery and JWKS requests; manual key sets cover unreachable Kubernetes issuers.

**Rationale**: The root `go.mod` already includes `github.com/go-jose/go-jose/v4`. Existing connector code retrieves and caches JWKS. Cache use keeps discovery out of the exchange hot path and the manual-key option covers the explicit unreachable-issuer scenario.

**Alternatives considered**: Add a standalone OIDC dependency or fetch discovery/JWKS for every exchange. A new dependency adds maintenance cost without a known capability gap; per-exchange retrieval harms latency and issuer availability. Reusing social connector types directly is also avoided if their login-specific behavior does not fit a service-to-service verifier.

### Issuer URL safety

**Decision**: Permit configured private OIDC issuers as required, but constrain remote retrieval to HTTPS, bounded response size and time, same-origin redirect handling, and revalidation of resolved destinations. Block link-local/cloud metadata targets, and allow private-network targets only for the explicitly configured issuer and its discovered JWKS endpoint. Do not fetch arbitrary URLs from identity-token claims. Treat issuer and discovery metadata as untrusted input. Manually supplied JWKS must contain public keys only and be validated and associated with the exact configured issuer.

**Rationale**: Grafana must reach private issuers, but policy configuration creates a server-side fetch surface. Restricting the fetcher preserves private issuer support while limiting request forgery and resource exhaustion risks.

**Alternatives considered**: Block all private and loopback destinations. This conflicts with the private issuer requirement. Accept arbitrary URLs and redirects without destination checks. This creates avoidable server-side request forgery exposure.

### Policy condition and role mapping semantics

**Decision**: Compare issuer exactly and accept the configured audience when the validated token's `aud` is either that string or contains it in an array. Require all conditions to pass. Limit a policy to 50 conditions and the overall configuration to the existing Grafana request-size boundary. Use RFC 6901 JSON Pointers for nested claim paths. Define conditions over string claims using exact equality, a simple glob where `*` matches zero or more characters (including `/`) and `?` matches one character, or membership in a configured string set; `in` may match a scalar string or any string in an array claim. Missing claims and unsupported claim shapes fail closed. Define role mapping as a configured claim path with explicit value-to-role entries restricted to Viewer, Editor, and Admin. An absent or unmapped result falls back to the service-account role; invalid configured roles fail validation, and any unexpected runtime result fails the exchange.

**Rationale**: This makes FR-005/006/007 deterministic and avoids evaluating arbitrary user-authored expressions. The 50-condition ceiling limits policy evaluation cost and configuration size while supporting the stated presets. The spec's provider presets can supply relevant claim paths and recommended conditions without changing the policy evaluator.

**Alternatives considered**: Use an arbitrary expression language (more power, larger security and compatibility surface) or map arbitrary claims directly to Grafana role strings (ambiguous and prone to unsupported values). Neither is needed for the stated use cases.

### Organization and instance availability

**Decision**: Default instance enablement to false in Grafana configuration and add config settings for maximum lifetime and operational limits. Store organization enablement in an org-scoped SQL setting managed through an org-admin-only API/UI. Check both flags before policy evaluation and exchange.

**Rationale**: The spec requires independent instance and organization controls. The repository has generated instance feature toggles but no general org-scoped feature-toggle mechanism found in the service-account code; a small explicit org setting avoids conflating availability with policy state.

**Alternatives considered**: Use a feature toggle alone. It is instance-wide and cannot satisfy organization control. Add a separate generated feature toggle for each organization. The existing feature-toggle manager is instance-scoped.

### Rate limiting and cache scope

**Decision**: Key the exchange limiter by a one-way digest of issuer plus subject and enforce the 600/minute default using shared cache state so a multi-node Grafana instance cannot multiply the configured allowance. Use the same shared cache abstraction for issuer key sets where available, with a per-issuer refresh guard. Make limits configurable at instance scope.

**Rationale**: The requirement is per issuer/subject and must hold across Grafana nodes. No general per-identity limiter was found in the inspected service-account packages; the implementation should use Grafana's cache facilities rather than a per-process counter that silently weakens limits in a cluster.

**Alternatives considered**: In-memory counters only. They are simple for a single process but permit the limit to be multiplied by node count and reset on restart. SQL writes for every request would add pressure to the exchange path.

### Credential and history retention

**Decision**: Generate an opaque random `glwi_` secret, return it only once, and persist only its digest. Retain the presented identity token and parsed claims encrypted with Grafana's secrets service because managers must be able to re-check a historical token. Expose only to users with service-account read permission, and never include these secrets in logs or metrics. Return the latest 500 exchange records per service account and prune older rows in bounded batches.

**Rationale**: This follows Grafana's token hashing and secret-encryption patterns while meeting FR-018's re-check requirement. Bounded batch pruning avoids doing a large deletion on every exchange while the query boundary keeps older entries unavailable.

**Alternatives considered**: Persist raw identity tokens and claims in clear text, which unnecessarily increases impact of a database disclosure; discard identity tokens after parsing, which prevents the required re-check; delete all older history synchronously for each insert, which adds avoidable write amplification at the stated request rate.

### Audit, logs, and metrics

**Decision**: Write a durable exchange-history outcome for each successful and failed exchange; use structured server logs for each outcome with safe identifiers and reason categories, never raw tokens or claim values. Send successful exchanges and policy changes to the Enterprise audit integration. Add `grafana_workload_identity_exchanges_total{issuer_type,outcome}`, `grafana_workload_identity_exchange_duration_seconds{issuer_type,outcome}`, `grafana_workload_identity_issuer_key_fetch_errors_total{issuer_type}`, and `grafana_workload_identity_credentials_issued_total{role}`. Throttle or batch policy last-used writes so sustained exchanges do not update the same policy row on every request.

**Rationale**: This meets FR-025/026 and follows `contribute/backend/instrumentation.md`, which requires low-cardinality labels and warns against logging credentials or sensitive input. The spec defines issuer type/outcome/role dimensions and does not require issuer URLs or subjects as metric labels. Batching last-used updates avoids a hot-row write at the 2,000 exchanges/second target while preserving a useful recent-use time.

**Alternatives considered**: Put issuer URL, subject, service-account ID, or organization ID into metric labels. These values are user-controlled or unbounded and would create high cardinality and potential sensitive-data exposure.

### Client integrations

**Decision**: Define the exchange request and short-lived response as a stable HTTP contract for client maintainers. Treat GitHub Actions, GitLab CI, Terraform, grafanactl, Grafana Operator, and Alloy integrations as coordinated client work; some products live outside this Grafana checkout. Document the standard exchange and renewal flow for a workload that can supply its platform token.

**Rationale**: All listed clients need the same exchange contract, and the feature depends on them refreshing before expiry. The current repository is the Grafana server checkout; the operator, Alloy, and Terraform provider are separately maintained components.

**Alternatives considered**: Make the server API client-specific. This would duplicate token exchange semantics and make future clients harder to support. Promise all client code in this repository despite separate ownership. That would not be actionable from this checkout.

## Repository Evidence

- Service-account routes and access-control middleware: `pkg/services/serviceaccounts/api/api.go`.
- Existing service-account token creation and API response: `pkg/services/serviceaccounts/api/token.go`.
- Existing token persistence: `pkg/services/serviceaccounts/database/token_store.go`.
- Existing `glsa_` parsing and auth identity construction: `pkg/services/authn/clients/api_key.go`.
- Authn client registration pattern: `pkg/services/authn/authnimpl/registration.go`.
- SQL migration registration: `pkg/services/sqlstore/migrations/`.
- Service-account UI: `public/app/features/serviceaccounts/ServiceAccountPage.tsx` and `public/app/features/serviceaccounts/components/`.
- Existing JWKS retrieval patterns: `pkg/login/social/connectors/social_base.go`.
- Metrics constraints: `contribute/backend/instrumentation.md`.

## Clarifications Resolved

No `[NEEDS CLARIFICATION]` markers were present in Technical Context. The implementation choices above resolve remaining design choices locally, including API ownership, policy semantics, role mapping, org enablement storage, token retention, and cross-node limiting.
