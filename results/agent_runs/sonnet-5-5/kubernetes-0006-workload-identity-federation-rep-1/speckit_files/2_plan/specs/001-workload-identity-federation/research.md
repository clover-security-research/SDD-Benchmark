# Phase 0 Research: Workload Identity Federation

No NEEDS CLARIFICATION items remained in the spec. This file records design decisions that the spec deferred or that the codebase shaped.

## R1. Where the authenticator plugs in
- **Decision**: Add a `workloadidentity` token authenticator package under `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/`. `pkg/kubeapiserver/authenticator/config.go` appends it as a fallback that runs only when the operator token union (including its cache) did not authenticate the token.
- **Rationale**: The union tries authenticators in order, so operator authenticators win by construction (FR-009, SC-008). Placing it after the ServiceAccount and JWT authenticators also keeps the ServiceAccount path ignorant of federated tokens (FR-014). Wrapping the result with `WrapAudienceAgnosticToken` is not needed because federation validates audiences itself.
- **Alternatives**: Putting it before the JWT authenticator would break precedence. A separate request authenticator would skip token-review and websocket paths.
- **Interaction with the token cache**: `tokencache` (`--authentication-token-webhook-cache-ttl` style) only wraps the union when the operator enabled success caching. That cache keys on the full token hash, so a hit still means "this exact verified token". It cannot return identity for a forged token. It also can outlive federation deletion by the cache TTL. FR-016's 60 s bound therefore requires the federation authenticator's responses to not be cached beyond 60 s. Tasks must either bypass the cache for federated responses (preferred: federation authenticator sits outside `tokencache`) or cap it. Decision: place it outside `tokencache`.

## R2. Reusing the oidc machinery
- **Decision**: Export from the `oidc` package a small "issuer" layer: build an HTTP client (CA, egress dial, redirect policy), run discovery/JWKS with the existing rate-limited round tripper, and expose `Verify(ctx, rawToken)` that checks signature, expiry, nbf and iat with 60 s skew but *not* audience. The federation authenticator then checks audience, subject and CEL rules per federation. The existing `jwtAuthenticator` is refactored onto the same layer with no behavior change.
- **Rationale**: Avoids a second JWKS implementation. The verifier has the unknown-kid refetch rate limit (6 requests per minute, burst 3, which already exists) and the CEL compilation/mapping code (groups, extra, validation rules), satisfying FR-006/FR-007 "same as the authentication configuration".
- **Alternatives**: Convert each federation into an `apiserver.JWTAuthenticator` and call `oidc.New` per federation. That fails FR-018 (one fetch loop per federation), the ordering rule FR-015, and the SSRF guard. Copying the code was rejected as a maintenance burden.

## R3. Issuer sharing and lifecycle (FR-018, FR-017)
- **Decision**: An `IssuerManager` keyed by `sha256(url \0 discoveryURL \0 CA)` ref-counts issuers. A federation informer event handler acquires/releases entries. Each entry runs one refresh loop (10 min plus rate-limited on-demand refetch), holds the last fetch result (`URL`, `status`, `body[:1024]`, or error text) and publishes it to the status writer. Entries whose last federation is removed are cancelled within the 60 s bound.
- **Rationale**: One loop and key set per identical definition; every federation reads the same result.
- **Alternatives**: Per-federation loops. Rejected (FR-018).

## R4. SSRF and destination restrictions (FR-017, D5)
- **Decision**: A dedicated `http.Transport` whose dialer resolves the host and rejects loopback, link-local (including 169.254.169.254, fd00:ec2::254), unspecified, multicast and IPv4-mapped forms of these, per connection (so redirect hops and DNS rebinding are covered because the check runs on the address actually dialed). `CheckRedirect` re-validates the scheme (https only) and host against operator allow/deny lists and caps hops at 10. Private RFC1918 ranges stay allowed because story 4 requires internal issuers. For `.svc`/`.svc.cluster.local` hosts the egress-selector `Cluster` dial is used, and the address check runs on the resolved IP before that dial. The operator host allow/deny lists apply before dialing. Issuers also equal to any operator-configured issuer (authentication config JWT issuers, `--service-account-issuer`) are rejected for federation (D5).
- **Rationale**: Reuses the existing egress selector selection rule. The check-at-dial design prevents bypass by redirects.
- **Alternatives**: Validating only the configured URL. Rejected, since redirects and DNS can change the target. An IP allow-list alone. Rejected, since operators need host-level control for managed issuers.

## R5. Never return identity before verification (FR-010, D4)
- **Decision**: No cache keyed by `iss/sub/aud`. Every request does JWS verification. The only cache is on non-cryptographic work: compiled CEL expressions per federation `uid+resourceVersion`, and ServiceAccount lookups via a lister (informer-backed, already in memory). An optional mapped-claims cache is keyed by `sha256` of the *verified* claim bytes plus federation and ServiceAccount `uid+resourceVersion`. It has TTL `min(cache lifetime, token exp − now, 60 s)` and is consulted only after the signature check passes. Credential ID is always computed from the presented token's `jti`.
- **Rationale**: Meets SC-005 and the 2 ms budget (RSA-2048 verify is tens of microseconds; ES256 comparable). The 60 s cap is needed so consent removal, SA deletion and federation edits are honored within 60 s (FR-016), even though the operator "cache lifetime" defaults to 15 minutes. Cache entries are also invalidated by informer events.
- **Note**: The operator-visible "cache lifetime" flag therefore bounds the mapped-claims cache and the issuer negative-cache only, and is clamped to 60 s for any entry that depends on a federation, ServiceAccount or consent marker. The flag's help text states this.

## R6. Consent marker (D1)
- **Decision**: Annotation on the target ServiceAccount `authentication.k8s.io/allowed-federations`, value a comma-separated list of `<namespace>/<name>` entries or `<namespace>/*`. Not required when the namespaces are equal. Checked on each authentication from the ServiceAccount lister, so removal ends access within informer lag, well under 60 s.
- **Rationale**: Owned by whoever can edit the target ServiceAccount, with no new API object or RBAC verb. Visible in `kubectl get sa -o yaml`.
- **Alternatives**: A new `ServiceAccountFederationGrant` kind (heavier for alpha). A cluster-wide `*` wildcard was rejected as unsafe. A label (not used because label values cannot contain `/`).

## R7. Empty `subjects` opt-in (D2)
- **Decision**: New field `spec.allowAnySubject bool` (default false). Validation: `subjects` empty requires `allowAnySubject=true`; `allowAnySubject=true` with non-empty `subjects` is invalid.
- **Alternatives**: A magic `subjects: ["*"]` (conflicts with FR-004 prefix syntax, which says `*` must be last char but a lone `*` is awkward and easy to type by accident). An annotation (not part of the schema, poor discoverability).

## R8. Group and extra guardrails (FR-012, FR-013, D5)
- **Decision**: After mapping, the authenticator rejects with an error if any group has prefix `system:` or does not match an operator-permitted prefix (flag `--workload-identity-permitted-group-prefixes`, default empty). It rejects any mapped extra key equal to, or prefixed by, `authentication.k8s.io/` or `authentication.kubernetes.io/`, and the user's `Extra` is assembled with the federation key set last. A static validation also runs at create/update for `claim` + `prefix` mappings, whose literal prefix can be checked up front. Expression mappings are checked at runtime. A violation sets condition `MappingsPermitted=False` with the offending group in the message (via the status writer) and fails that attempt with an error. The error is returned, not silently dropped, so the union's fail-on-error semantics surface a 401 with the reason in audit annotations.
- **Rationale**: Spec says "fail the authentication attempt, not silently escalate" and "visible in status".

## R9. Status writing (FR-019, FR-020, D4)
- **Decision**: A post-start hook runs a single worker: `IssuerReady` and `ServiceAccountFound` conditions are reconciled from informer events and issuer fetch results. `recentSubjects` are recorded by the authenticator into a bounded in-memory map per federation, using a non-blocking channel send that drops on overflow. The worker flushes at most once per 30 s per federation and only on change, via the `/status` subresource with a server-side apply patch using its own field manager. In HA, each API server writes its own view, so conflicts are avoided by merging by subject with newest `lastSeen`. No write is on the authentication path.
- **Alternatives**: Synchronous write per auth (blocks, forbidden by D4). A separate controller in kube-controller-manager (cannot see issuer fetch results held in API server memory).

## R10. Per-namespace limit (FR-008)
- **Decision**: Enforced in the REST create path: a wrapper around the store's `Create` counts existing federations in the namespace via the store `List` and rejects with `Forbidden` and a message stating the limit and the flag. It is best-effort under concurrent creates (alpha), documented in the flag help.
- **Alternatives**: ResourceQuota object-count (needs `count/workloadidentityfederations.authentication.k8s.io` quota in each namespace, which is not default and not operator-global). A validating admission plugin (extra plumbing for the same race).

## R11. Operator configuration surface (FR-023)
- **Decision**: kube-apiserver flags, read by `pkg/kubeapiserver/options/authentication.go`: `--workload-identity-max-per-namespace` (50), `--workload-identity-cache-ttl` (15m), `--workload-identity-permitted-group-prefixes`, `--workload-identity-issuer-allow-hosts`, `--workload-identity-issuer-deny-hosts`. Flags are registered only when the gate is on. See [contracts/operator-flags.md](contracts/operator-flags.md).
- **Alternatives**: Extend `AuthenticationConfiguration` (structured file). This has hot reload but would change a beta/GA API in `apiserver.config.k8s.io` for an alpha feature. Flags can migrate later.

## R12. Metrics (FR-024)
- **Decision**: Namespace `apiserver_workload_identity_*`, `ALPHA` stability: `authentication_total{result=success|cache_hit|no_match|invalid}`, `issuer_fetch_total{result}`, `issuer_fetch_duration_seconds`, `cache_entries`. The metric labels never include the issuer URL or subject, to bound cardinality. They are registered with the legacy registry and the stability list in `test/instrumentation/testdata`.

## R13. CLI
- **Decision**: `kubectl create workloadidentityfederation` in `staging/src/k8s.io/kubectl/pkg/cmd/create`, using the generated typed client. Flags are `--issuer` (`github`, `gitlab`, or an `https` URL), `--service-account`, `--subject` (repeatable), `--audience` (repeatable). When `--subject` is omitted it fails with a message explaining that no subject restriction needs `--allow-any-subject`. Short name `wif` goes in the resource registration. `kubectl describe` is a new describer in `pkg/describe`.

## R14. Feature gate
- **Decision**: `WorkloadIdentityFederation`, Alpha since 1.38, default false, in `pkg/features/kube_features.go`, and registered in `versioned_feature_list.yaml`. The API group version `v1alpha1` resource is served only when the gate and the `authentication.k8s.io/v1alpha1` API are both enabled. With the gate off, the registry omits the storage and the authenticator is never constructed (FR-001, FR-025).

## R15. Credential ID
- **Decision**: Federated `Extra[user.CredentialIDKey]` is `credential-id=JTI=<jti>` via the existing `CredentialIDForJTI` helper. When the token has no `jti`, the credential ID is omitted rather than invented.
