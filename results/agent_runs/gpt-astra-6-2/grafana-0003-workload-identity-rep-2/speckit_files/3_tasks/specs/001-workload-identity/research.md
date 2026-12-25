# Research decisions

## Authentication and permissions

**Decision.** Reserve the glwi_ prefix at bearer dispatch, including when presented alongside a valid session. Reuse Grafana's signing-key infrastructure with a distinct token purpose and validation profile. Distribute current and overlapping public keys to each replica before serving credentials signed by a new key. Retain old verification keys through the maximum outstanding lifetime. Refresh in the background. Reconstruct authn.Identity with one org, signed account identifiers, role and scoped permissions. Do permission resolution at exchange using the mapped basic role plus applicable explicit account grants. Skip synced-user lookup, permission synchronization and API-key last-used hooks. Carry the same authorized identity into namespace-based APIs.

**Rationale.** The API-key client in `pkg/services/authn/clients/api_key.go` reads storage, and `pkg/services/authn/authnimpl/service.go` can try another client after a failure. Priority alone cannot enforce terminal failure. `pkg/services/signingkeys/` provides the key-management seam. Validate all header, query and namespace org selectors against the signed org, even if normal selector precedence would hide a conflicting value.

**Alternatives considered.** Short-lived API key rows violate the authentication read budget. A process-local cache with SQL on miss fails on a new replica. For large permission sets, encode a signed content digest referencing an immutable permission snapshot pre-distributed to serving replicas. Keep snapshots through expiry and require readiness before accepting tokens. Validate realistic large grants against proxy header limits before selecting inline encoding for small snapshots.

## Trust resolution

**Decision.** Reuse go-jose verification patterns from `pkg/services/auth/jwt/key_sets.go`. Use only preconfigured exact issuers for discovery. Pin hosted keys to the provider's published locations (GitHub Actions /.well-known/jwks, GitLab.com /oauth/discovery/keys). Validate metadata issuer equality for discovery and use the advertised jwks_uri. Use asymmetric signature algorithms explicitly supported by the verifier and key type. Check exp and optional nbf with 60 seconds of leeway. Do not trust embedded key URLs. Kubernetes pasted public signing keys apply only to their owning policy revision, even across identical issuer strings. Never fetch on the offline path.

**Rationale.** The existing JWT auth service uses instance-level configuration. Here independent managers can choose different trust anchors. Only disclose candidate details after verification against that candidate's trust source. Share discovery results by exact issuer for 15 minutes by default. Coalesce misses, share a per-issuer refresh lease and last-attempt timestamp across replicas, and retry verification once for unknown kid. Never accept a token that still fails.

**Alternatives considered.** Following issuer URLs directly from a presentation would give unauthenticated callers access to Grafana's network. Use one bounded TLS client for management checks and exchange with certificate verification, deadlines, response size limits and operator-controlled egress for approved private routes. Check resolved addresses at dial time and revalidate redirects and JWKS destinations. Block metadata and link-local destinations, omit ambient credentials, and display bounded sanitized upstream text.

## Policy language and storage

**Decision.** Reuse the JMESPath evaluator underlying `pkg/services/authn/clients/jwt.go` with a workload-specific result whitelist. Store conditions in a portable serialized array alongside indexed policy routing columns. Use Grafana's SQL migrations and transactions. For account quota and issuance/mutation races, serialize on durable ownership records, using dialect-appropriate locking and retry on conflict. Back shared quota windows and refresh leases with atomic SQL updates for the initial release. Retain protected original ID tokens with envelope encryption through Grafana's secrets service.

**Rationale.** SQL is available in all supported backend deployments, including SQLite. Writes at exchange and discovery time are outside the per-request auth budget. Server timestamps and UID tie-breaking give the same ordering on each replica. Manager-only rechecks require a recoverable presentation.

**Alternatives considered.** Local counters multiply limits by replica count. Hashing presentations prevents rechecks. Storing unprotected tokens or displaying them to viewers makes history a credential source.

## Management, diagnostics and delivery

**Decision.** Extend `pkg/services/accesscontrol/ossaccesscontrol/service_account.go` View/Admin sets with scoped trust-policy read/write actions. Use existing permission metadata and UID resolution in the React service account pages and backend routes. Register bounded Prometheus metrics once via the injected registerer. Send sanitized events to an enterprise audit adapter. Publish a common client exchange contract and validate downstream clients against this checkout.

**Rationale.** Existing account grants already express team delegation. Server authorization covers direct requests regardless of UI visibility. Run identifiers belong in structured logs and history, while the metric dimensions remain bounded.

**Alternatives considered.** An org-admin-only editor excludes the delegated manager. Forking provider and operator implementations into Grafana would disconnect the integration work from their release pipelines.
