# Research: Namespaced Workload Identity Federation

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Date**: 2026-12-24

This document resolves the technical choices the plan depends on. The spec has no `[NEEDS CLARIFICATION]` markers, so the items below are design decisions and the repository facts behind them.

## Repository facts that constrain the design

| Fact | Where | Consequence |
|---|---|---|
| Token authenticators are combined in one union, then wrapped by a token-hash cache (`tokencache.New`) | `pkg/kubeapiserver/authenticator/config.go` (around the `tokenunion.New` call) | A federation authenticator placed inside that union would be cached by token hash. A successful result would then outlive `exp` (violates FR-011 and US1 AS4). It must sit outside the operator cache. |
| The union returns on the first success. Errors are aggregated when `FailOnError` is false. | `staging/src/k8s.io/apiserver/pkg/authentication/token/union/union.go` | Federation can use the existing union semantics for "try each federation, succeed if any passes, report failure only if all fail" (FR-010, edge case 1). |
| The OIDC authenticator builds a go-oidc `RemoteKeySet` per `oidc.New` call, with a rate-limited, metrics-wrapped transport, and maps claims through CEL. Its claim mapping and validation helpers are unexported. | `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/oidc.go` | Creating one OIDC authenticator per federation would fetch the same keys once per federation. That conflicts with the "shared keys" edge case. Reuse needs a small refactor, see D3. |
| `staging/` must not import `k8s.io/kubernetes`. Feature gates live in `pkg/features/kube_features.go` (kube) and `staging/src/k8s.io/apiserver/pkg/features/kube_features.go` (generic). | repo `AGENTS.md`; both feature files | The federation authenticator lives in `pkg/kubeapiserver/`, not `staging/`. It can check the gate and read kube types. |
| `serviceaccount.MakeUsername` and `MakeGroupNames` produce the built-in identity of a ServiceAccount. `user.CredentialIDKey` already carries a token ID into extra data. | `staging/src/k8s.io/apiserver/pkg/authentication/serviceaccount/util.go`, `staging/src/k8s.io/apiserver/pkg/authentication/user/` | FR-013 is met by calling the same helpers the bound-token path uses, so the identity matches exactly. |
| Apiserver-side controllers already exist as a pattern (`clusterauthenticationtrust`, `legacytokentracking`). | `pkg/controlplane/controller/` | Discovery, key refresh and status writes can run as a controller started with the kube-apiserver, using a loopback client. |
| RBAC aggregation: `admin` selects `aggregate-to-admin`; `edit` selects `aggregate-to-edit` and carries the `aggregate-to-admin` label; `view` selects `aggregate-to-view` and carries `aggregate-to-edit`. | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` | Write verbs labelled `aggregate-to-admin` reach only `admin`. Read verbs labelled `aggregate-to-view` reach `view`, `edit` and `admin`. This matches FR-026 exactly. |
| The `go-oidc/v3` package is already vendored. `oidc.NewRemoteKeySet` and `oidc.NewVerifier` are public. | `vendor/github.com/coreos/go-oidc/v3/oidc/` | No new module dependency is expected. |
| The in-tree release tracks `remove in 1.41` comments, and the spec targets beta in 1.41. | `pkg/features/kube_features.go` | Alpha is set to 1.39 (D10). |

## Decisions

### D1. Authenticator placement and order

- **Decision**: Build the federation authenticator as a separate `authenticator.Token`. Combine it with the operator token authenticators as `union(tokencache(operatorUnion), federationAuth)`, with the federation last. The federation authenticator is constructed only when the `WorkloadIdentityFederation` gate is on.
- **Rationale**: FR-009 and FR-015 need operator authenticators to run first and win, and federations to be consulted only when nothing else accepted the token. Keeping the operator cache unchanged means operator behavior does not change at all.
- **Alternatives considered**:
  - *Add federation to the existing union before the cache.* Rejected: the token-hash cache would keep federated successes past `exp`.
  - *Put federation into the cache with a shorter TTL.* Rejected: it still caches successes past `exp` for the TTL, and FR-016 forbids that.

### D2. Verified-identity cache (FR-008, FR-016, SC-004)

- **Decision**: Every request runs signature and time checks. The cache stores only the derived identity (username, UID, groups, extra) and is keyed by a hash of: federation UID and generation, ServiceAccount UID and resourceVersion, issuer, `sub`, `aud`, and the raw values of the claims that feed group and extra mappings. TTL is the operator-set lifetime (default 15 minutes). Entries are dropped when their federation or ServiceAccount changes.
- **Rationale**: Including the mapping inputs in the key prevents a stale group from being returned when two tokens for the same subject carry different group claims. The spec's `(iss, sub, aud, federation)` key would be wrong for group mappings.
- **Alternatives considered**:
  - *Key on `(iss, sub, aud, federation)` only.* Rejected: stale groups for tokens with different group claims.
  - *Cache by hash of the whole token.* Rejected by the spec's Assumptions: the PRD measured a 4% hit rate, and it still caches successes past `exp` unless `exp` is re-checked.
- **Measurement gate**: SC-004 is measured by the benchmark in `pkg/kubeapiserver/authenticator/federation/`. If the p99 budget is missed with the cache on, switch to the fallback described in the spec's Assumptions and record the result in plan.md before code freeze.

### D3. Signature verification and key-set sharing (FR-018, edge case "same issuer")

- **Decision**: Keep one shared issuer entry per canonical issuer configuration (issuer URL, discovery URL, CA bytes). Each entry owns one `oidc.RemoteKeySet` built on the rate-limited, metrics-wrapped HTTP client already used by the OIDC authenticator, plus a 10-minute refresh. Each federation gets its own `oidc.NewVerifier` over that shared key set, with its own audience and time-tolerance settings. The verifier is set up with `SkipClientIDCheck` and audiences are checked by the federation code, since a federation may list several audiences.
- **Rationale**: Gives shared keys and one fetch cycle, uses the public go-oidc API, and avoids a second JWT parser.
- **Required refactor**: The claim-mapping and validation code in the OIDC package is unexported. The plan extracts the CEL evaluation of `claimValidationRules` and the claim mapping into an exported helper in the same package (no behavior change for the OIDC authenticator). This is the "reuse existing mechanisms" point in the spec's Assumptions.
- **Alternatives considered**:
  - *Call `oidc.New` once per federation.* Rejected: N fetches per issuer, and it forces the username mapping the federation must not use.
  - *Copy the mapping code into the federation package.* Rejected: two CEL paths that can drift apart.
  - *Use the `pkg/serviceaccount` `PublicKeysGetter` pattern.* Considered: it has a cache age and listener model that fits 10-minute refresh. It targets the ServiceAccount issuer, though, and does not do CEL mapping, so it is not reused directly.
- **Risk**: The refactor touches a shared package. Mitigation: its existing unit tests (`oidc_test.go`) must pass unchanged.

### D4. Discovery, status and the failure message (FR-019 to FR-021)

- **Decision**: A controller in the kube-apiserver fetches the discovery document and key set when a federation is created or updated. It re-fetches every 10 minutes and when a token carries an unknown `kid`. The `IssuerReady` message is built from the fetched URL, the final HTTP status (after redirects), the first 1 KiB of the body, or the connection or TLS error text.
- **Rationale**: The spec requires redirects to be followed as the standard client does. Keeping the first 1 KiB of the body follows the Assumptions on untrusted input.
- **Alternatives considered**: *Fetch only on first use.* Rejected: FR-018 requires fetching on create or update, so `IssuerReady` is accurate before any token arrives.

### D5. ServiceAccount and federation lookups; 60-second revocation (FR-017, FR-019, SC-003)

- **Decision**: Use informers for `WorkloadIdentityFederation` and `ServiceAccount`, started from the kube-apiserver's loopback client, with listers read on each request. Revocation is bounded by informer propagation latency, which is well under 60 seconds in normal operation. A tracked "last seen" time per ServiceAccount enforces the grace period (FR-019).
- **Rationale**: A live GET per request would add load to the API server and break SC-004. Informers meet the 60-second bound with margin.
- **Alternatives considered**: *Live GET per request.* Rejected on SC-004. *Poll on a timer.* Rejected: it cannot give a deterministic bound.

### D6. Recent subjects and status write coalescing (FR-022)

- **Decision**: An in-memory tracker per federation keeps the 20 most recently seen distinct subjects. It writes to `status.recentSubjects` at most once per flush interval (default 60 seconds), and only when the set changed.
- **Rationale**: Satisfies "a request does not cause a status write" and keeps a steady-state write rate low.
- **Alternatives considered**: *Write on every new subject.* Rejected: a busy pipeline fleet causes a write storm. *A separate subresource.* Rejected by the spec's Assumptions for alpha.

### D7. Cross-namespace consent (FR-005, FR-012)

- **Decision**: The target ServiceAccount must carry the annotation `authentication.k8s.io/allowed-federation-namespaces`, whose value is a comma-separated list of namespace names. A federation in namespace `N` may reference the ServiceAccount only if `N` is listed. Without it, the federation reports `ServiceAccountFound`/reference not permitted and authenticates nothing. Admission of the reference is checked both at create/update and at authentication time, so removing the annotation takes effect within the informer latency.
- **Rationale**: Consent is set by the owner of the target namespace, and it needs no new API object. Checking at authentication time closes the window after consent is withdrawn.
- **Alternatives considered**: *A new `ServiceAccountFederationPermission` object.* Rejected for alpha: more API surface for one field. *Labels instead of annotations.* Rejected: labels are for selection, and this value is a list.

### D8. Identity shape (FR-013, FR-027)

- **Decision**: The username comes from `serviceaccount.MakeUsername`, the UID is the ServiceAccount UID, and built-in groups come from `serviceaccount.MakeGroupNames`. Mapped groups get the configured prefix. Extra data gets `authentication.kubernetes.io/workload-identity-federation` = `<namespace>/<name>` and `user.CredentialIDKey` = the token `jti`.
- **Rationale**: Reusing the exact helpers keeps federated and bound-token identities identical, which is what RBAC and audit tooling depend on.

### D9. RBAC for the new resource (FR-026)

- **Decision**: Bootstrap ClusterRoles get the rules with these labels. Write verbs (`create`, `update`, `patch`, `delete`) get `rbac.authorization.k8s.io/aggregate-to-admin: "true"`. Read verbs (`get`, `list`, `watch`) get `rbac.authorization.k8s.io/aggregate-to-view: "true"`.
- **Rationale**: This is the aggregation the repository already uses, and it yields exactly the matrix in FR-026. No new role is created.

### D10. Feature gate and version

- **Decision**: Add `WorkloadIdentityFederation` to `pkg/features/kube_features.go` as `Alpha` from `1.39`, default `false`. The API version is `authentication.k8s.io/v1alpha1`.
- **Rationale**: The spec puts beta at 1.41. The in-tree gate comments suggest the development release is 1.39 (the newest removal markers refer to 1.41).
- **Assumption to confirm**: The exact milestone. If the release team assigns 1.40, change the single `Version` value and nothing else.

### D11. Flags (FR-008, FR-019)

- **Decision**: Add three kube-apiserver flags to `BuiltInAuthenticationOptions` in `pkg/kubeapiserver/options/authentication.go`: `--authentication-federation-max-per-namespace` (default 50), `--authentication-federation-cache-ttl` (default 15m), and `--authentication-federation-serviceaccount-grace-period` (default 24h; 0 disables).
- **Rationale**: Operators already configure authentication through these options. Flags are used because FR-008 requires them to be set by the operator, not by namespace users.

### D12. Observability (FR-028, FR-029)

- **Decision**: Add component-base metrics next to the OIDC metrics (`staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/metrics.go` is the pattern) in the federation package. Federation create, update and delete are audited as ordinary API writes. Federated requests show the ServiceAccount as user and the federation in extra data.
- **Rationale**: Same metric style as the rest of the authenticator stack. No new audit mechanism.

### D13. Client tooling (FR-024, FR-025)

- **Decision**: `kubectl create workloadidentityfederation` (alias `wif`) lives in `staging/src/k8s.io/kubectl/pkg/cmd/create/`. The `--issuer github|gitlab` shortcut sets the public issuer URL. Describe output is added in `staging/src/k8s.io/kubectl/pkg/describe/describe.go`. `kubectl auth whoami` already prints extra data, so it needs no code change; its output is covered by a test.

## Open risks carried into the plan

1. **SC-004 latency budget** (2 ms p99 at 1,000 req/s). The spec notes that the 1.1 ms cost is unmeasured. A benchmark runs before code freeze. The fallback is in the spec's Assumptions.
2. **Shared-verifier refactor (D3)** touches the OIDC package. Its tests are the regression gate.
3. **Informer latency and the 60-second bound (D5)**. The integration test measures it; SC-003 needs 100 trials.
