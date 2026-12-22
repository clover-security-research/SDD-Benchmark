# Phase 0 Research: Namespaced Workload Identity Federation

**Feature**: `001-workload-identity-federation` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

Nobody was available to answer questions, so each decision below was made from the spec, the existing code in this repository and Kubernetes API conventions. Decisions marked **(confirm at KEP)** should be raised at the design-partner review together with the spec's "Security decisions that differ from the PRD".

Code references are to the tree at `d576041686e`.

---

## R1. Where the API lives and how it is served

**Decision**: Add `WorkloadIdentityFederation` (with a `/status` subresource) to the existing `authentication.k8s.io/v1alpha1` group version:

- External types: `staging/src/k8s.io/api/authentication/v1alpha1/types.go` (that package already exists and holds `SelfSubjectReview`).
- Internal types: `pkg/apis/authentication/types.go`; conversion, defaults and validation in `pkg/apis/authentication/{v1alpha1,validation}`.
- Registry: `pkg/registry/authentication/workloadidentityfederation/{strategy.go,storage/storage.go}`, wired in `pkg/registry/authentication/rest/storage_authentication.go` through a new `v1alpha1Storage` method that registers the resource only when `utilfeature.DefaultFeatureGate.Enabled(features.WorkloadIdentityFederation)`.

`authentication.k8s.io/v1alpha1` is already in `genericAlphaAPIGroupVersionsDisabledByDefault` (`pkg/controlplane/instance.go:510`). Serving the resource therefore needs both the feature gate and `--runtime-config=authentication.k8s.io/v1alpha1=true`. That is standard for alpha APIs and satisfies FR-001: with the gate off the resource is never registered, whatever the runtime config says.

**Rationale**: FR-001 fixes the group/version/kind. Reusing the existing group version avoids a new API group and new aggregator priorities (`cmd/kube-apiserver/app/aggregator.go` already lists `authentication.k8s.io`). The registry layout follows `pkg/registry/certificates/podcertificaterequest`, a recent namespaced alpha resource with status.

**Alternatives considered**:
- A new `workloadidentity.k8s.io` group. Rejected: the spec fixes the group, and it would need a new group, priorities and RBAC wiring.
- A CRD installed by an addon. Rejected: the authenticator runs in kube-apiserver and must read the object before any addon exists. Built-in types also get declarative validation, protobuf and generated clients.

Validation is hand-written in `pkg/apis/authentication/validation` because most of the rules (CEL compilation, subject pattern grammar, operator policy) can't be expressed as declarative `+k8s:` tags. Simple field constraints (required, max items, DNS label) also get declarative tags where the generator supports them, so `zz_generated.validations.go` stays consistent with hand-written validation. The existing `validation-gen` equivalence tests catch drift.

---

## R2. ServiceAccount consent for cross-namespace targets

**Decision**: Consent is an annotation on the target ServiceAccount:

```
authentication.k8s.io/workload-identity-federation-allowed-namespaces: "ci-system,release-tools"
```

The value is a comma-separated list of namespace names. Whitespace around entries is ignored. Entries that aren't valid DNS labels are ignored, and the federation's `ServiceAccountFound` message reports them. `*` is **not** supported: consent always names namespaces.

**Rationale**: FR-006 needs consent to be declared on the target ServiceAccount by someone authorized to update it. An annotation does exactly that, with no change to `core/v1`. A ServiceAccount field would need `core/v1` API review, field gating and drop-disabled-fields logic for an alpha feature that may change shape after design-partner feedback. Annotations on ServiceAccounts are already used for similar opt-ins (`kubernetes.io/enforce-mountable-secrets`).

**Alternatives considered**:
- A new `ServiceAccount.spec`-style field. Deferred to beta and recorded as a KEP question.
- RBAC-based consent: a RoleBinding in the target namespace granting the federation namespace's admins a `federate` verb on the ServiceAccount. Rejected for alpha. It's less discoverable for product teams (Story 4 wants "one consent declaration"), harder to show in `kubectl describe`, and it needs an authorization check against a synthetic subject.
- Allowing `*`. Rejected: it would let any namespace admin take over the ServiceAccount, which is exactly what FR-006 prevents.

---

## R3. Who may create a federation (create/update authorization)

**Decision**: The registry strategy checks authorization the way `pkg/registry/admissionregistration/validatingadmissionpolicy/authz.go` does. The strategy receives an `authorizer.Authorizer` and a ServiceAccount getter (backed by the shared informer, falling back to a live GET on miss). On create, and on any update that changes `spec` (generation bump), the check is:

| Target | Requirement |
|---|---|
| Same namespace | The requester is allowed `create` on `serviceaccounts/token` for `<ns>/<name>` (SubjectAccessReview-equivalent via the authorizer), **or** the ServiceAccount exists and lists its own namespace in the consent annotation. The ServiceAccount need not exist. |
| Other namespace | The target ServiceAccount exists at admission time **and** its consent annotation lists the federation's namespace. Being able to create tokens for it is not enough. |

Failure is a `Forbidden` error on `spec.serviceAccountRef` saying which of the two conditions applies and, for cross-namespace, the exact annotation to add:
`target ServiceAccount payments/deployer does not allow federations from namespace "ci-system"; an owner of that ServiceAccount must add "ci-system" to annotation authentication.k8s.io/workload-identity-federation-allowed-namespaces`.

**Rationale**: FR-006 and Story 4. Default `admin` and `edit` roles already have `create serviceaccounts/token` (`plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:171`), so same-namespace federation creates no new privilege. Cross-namespace targets depend only on consent, which reads FR-006 literally and is stricter than Story 4 scenario 4's wording ("must already be allowed to obtain tokens ... or the target must have consented"). Where those two disagree, the FR wins. **(confirm at KEP)**

**Alternatives considered**:
- A validating admission plugin under `plugin/pkg/admission/`. Rejected: admission plugins can be disabled by operators, and this check is a security invariant of the type. The VAP precedent puts the equivalent check in the strategy.
- Checking only on create, or only when `serviceAccountRef`/`issuer` change. Rejected: a user with only `update` on federations could retarget a federation to a privileged ServiceAccount, or widen its `subjects` or mappings.

---

## R4. Position in the authenticator chain and audience handling

**Decision**: When the gate is on, `pkg/kubeapiserver/authenticator/config.go` appends the federation authenticator **last** in `tokenAuthenticators`, after the webhook authenticator, wrapped with `authenticator.WrapAudienceAgnosticToken(config.APIAudiences, ...)` like the structured JWT authenticators.

- `tokenunion.New` tries authenticators in order and stops at the first success, so operator-configured authenticators always win (FR-013, Story 1 scenario 4).
- The federation's own audience check (FR-003) runs inside the authenticator and is independent of `--api-audiences`. The audience-agnostic wrapper then gives TokenReview `spec.audiences` the same semantics as other JWT authenticators (spec edge case "TokenReview").
- With the gate off, nothing is appended, so the chain is identical to today (FR-033, SC-007).

The existing `tokencache` wrapper (`TokenSuccessCacheTTL`, 10 s default, keyed by a hash of the full token) stays in front of the union. It caches only results for the exact token that was verified, which is compatible with FR-020. It adds at most 10 s to the revocation path, inside the 60 s budget.

**Rationale**: Placing federation last means it never adds latency to tokens other authenticators accept, and only adds the cost of an unverified `iss` parse plus a map lookup for tokens no one accepts.

**Alternatives considered**: Putting it before the webhook. Rejected because FR-013 requires every operator-configured authenticator to take precedence, and webhook auth is operator-configured.

---

## R5. Token verification engine and code location

**Decision**: New package `pkg/serviceaccount/federation` (authenticator, federation index, matching, result reuse) plus `pkg/serviceaccount/federation/issuer` (discovery and JWKS fetching, key cache, destination policy). These live in `k8s.io/kubernetes` rather than staging because they depend on kube-apiserver-only concerns: the ServiceAccount identity format from `pkg/serviceaccount`, kube feature gates and kube-apiserver options. The ServiceAccount token authenticator lives in `pkg/serviceaccount` for the same reason.

Per-token verification:

1. Parse the JWS compact token once with go-jose (`github.com/go-jose/go-jose/v4`, already vendored at v4.1.9). Reject anything other than compact JWS. Read the unverified `iss`.
2. Look up candidate federations by exact `iss` (index rebuilt from the informer, held behind `atomic.Pointer`). No candidates → return `false, nil` (not an error, so other errors from the union aren't masked).
3. Group candidates by issuer key `(url, discoveryURL, sha256(CA))`. For each group, verify the signature once against that group's key set using go-oidc's `oidc.NewVerifier(iss, keySet, &oidc.Config{SkipClientIDCheck: true, SkipExpiryCheck: true, SupportedSigningAlgs: oidc.AllValidSigningAlgorithms()})` (`github.com/coreos/go-oidc/v3`, vendored v3.22.0), then do our own time checks: `exp` required, `exp`/`nbf`/`iat` with 60 s skew, `exp - max(iat, nbf) <= maxTokenLifetime`. We do these ourselves because go-oidc's built-in `nbf` leeway is 5 minutes and it doesn't enforce a maximum lifetime.
4. For each federation in a verified group: audience ∩ effective audiences ≠ ∅, `sub` matches a pattern, claim validation rules pass, mappings evaluated (R8), ServiceAccount exists and consent still holds (R2).
5. Resolve ambiguity (R14) and build the identity (FR-016) with the existing `serviceaccount.MakeUsername`/`MakeGroupNames`. Extra: `authentication.k8s.io/federation` and, when `jti` is present, `user.CredentialIDKey` = `JTI=<jti>` (same format as the OIDC authenticator's `getCredentialID`).

**Sharing CEL semantics with structured authentication (FR-007, FR-009, FR-010)**: The federation's claim rule and mapping types (external API) are converted by a small adapter into the internal `k8s.io/apiserver/pkg/apis/apiserver` types (`ClaimValidationRule`, `PrefixedClaimOrExpression`, `ExtraMapping`). Then:

- Validation calls a new exported helper in `staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go`, `ValidateClaimValidationRulesAndMappings(compiler, rules, groups, extra, fldPath)`. It wraps the existing unexported `validateClaimValidationRules`/`validateClaimMappings` logic minus username/uid, so error messages and cost limits are identical.
- Evaluation uses a new exported `ClaimsEvaluator` in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/`, extracted from the existing `jwtAuthenticator.getGroups`/`getExtra`/claim-validation code paths (`oidc.go:1085-1183`, `1337`). `jwtAuthenticator` is refactored to call it. The existing `oidc_test.go` suite (several thousand table cases) guards against behaviour change.

**Rationale**: One code path for expression semantics means federations behave exactly like `AuthenticationConfiguration` (FR-007 says "same syntax, expression support and compile-time validation"). The staging change is an extraction, so staging still never imports `k8s.io/kubernetes`.

**Alternatives considered**:
- Synthesizing an `apiserver.JWTAuthenticator` per federation and calling `oidc.New`. Rejected. Each instance fetches its own keys (FR-022 requires sharing per issuer combination), it can't report HTTP status/content type for FR-026, it has no destination policy (FR-023), it forces a username mapping, and its async initialization has no per-federation status.
- Copying the CEL evaluation code into `pkg/serviceaccount/federation`. Rejected: the copy would drift.

---

## R6. Issuer key retrieval, refresh and rate limiting

**Decision**: `issuer.Cache` holds one `issuer.Entry` per distinct `(url, discoveryURL, sha256(CA))`, reference-counted by the federations that use it (FR-022). Each entry:

- Fetches the discovery document (`<discoveryURL or url>/.well-known/openid-configuration`) and the `jwks_uri` it names. Validates that `issuer` equals the federation's URL exactly (spec: no trailing-slash normalization) and that the JWKS has at least one usable signing key (RSA ≥ 2048, EC P-256/384/521, Ed25519).
- Refreshes every 10 minutes ± 10 % jitter, keeping the last good key set on failure (FR-022).
- On an unknown `kid`, triggers a refresh through `singleflight` (concurrent misses share one fetch) and a per-entry `rate.Limiter` of 6/minute with burst 3, matching the operator OIDC authenticator. When the limiter has no token the refresh is **refused, not queued**, and the token is rejected. This follows the pattern from `85a87b21f80` (`rateLimitedRoundTripper`), and the spec's key-rotation edge case requires it.
- Records the last fetch result (URL, HTTP status, content type, size, categorized reason, error text) for status (FR-026). Response bodies are never stored beyond parsing and never copied into status.
- Bounds each response with `io.LimitReader` at 1 MiB + 1 (exceeding is a categorized error) and each request with a 10 s `context.WithTimeout` (FR-024).
- Is closed when its reference count reaches zero. Entries are created only for federations admitted under the distinct-issuer cap (R10).

go-oidc's `RemoteKeySet` is not used, because it doesn't refresh periodically, can't report fetch diagnostics and can't be shared with a custom destination-checked client in the way needed. Instead `issuer.Entry` implements `oidc.KeySet` (`VerifySignature`) over an `atomic.Pointer[jose.JSONWebKeySet]`.

**Alternatives considered**: Reusing the operator authenticator's `asyncIDTokenVerifier`. Rejected for the reasons in R5.

---

## R7. Issuer destination policy (SSRF defence, FR-023)

**Decision**: All issuer fetches use a dedicated `http.Client` built by `issuer.NewClient(policy, egressLookup)`:

- **Dial-time IP check**: `net.Dialer.Control` inspects the **resolved** remote address of every connection, after DNS and before connect, and rejects it unless the policy allows it. This covers DNS rebinding and every redirect hop, because each hop dials again. Addresses are normalized with `netip.Addr.Unmap()` so IPv4-mapped IPv6 can't bypass the check.
- **Default deny**: unspecified, loopback (`127.0.0.0/8`, `::1`), link-local (`169.254.0.0/16`, `fe80::/10`, which covers `169.254.169.254` and `fd00:ec2::254`-style metadata via ULA), private (`10/8`, `172.16/12`, `192.168/16`, `fc00::/7`), CGNAT `100.64.0.0/10`, multicast, broadcast, NAT64 `64:ff9b::/96`, 6to4 `2002::/16` (it can embed private IPv4), the service cluster IP range(s) from `--service-cluster-ip-range`, and the API server's own advertised address.
- **Allow-list**: operators may allow CIDRs (`allowedNetworks`) and host names (`allowedHosts`, exact or `*.suffix`). An allowed host name still has its resolved IP checked against `allowedNetworks`, unless the host entry sets `allowAnyAddress: true` for an internal DNS name that resolves to private space.
- **In-cluster hosts** (`*.svc`, `*.svc.<cluster-domain>`) are denied by default. When the operator allows them (`allowInClusterServices: true`), they're dialed through the egress selector's `Cluster` network context, exactly like `egressSelectorType: cluster` in `AuthenticationConfiguration` (`oidc.go:339-345`). The IP check is skipped for those dials because the address is resolved by the cluster network.
- **Redirects**: `CheckRedirect` allows at most 5 hops, `https` only, and checks each new host against the host part of the policy. The IP part is enforced at dial.
- **Proxies**: `Transport.Proxy = nil`. Environment HTTP proxies are **not** used for federation fetches in alpha. With a proxy the API server can't see the destination IP, so the policy couldn't be enforced. Proxy support (with a host-name-only policy) is a recorded beta question. **(confirm at KEP)**
- **TLS**: system roots plus the federation's optional CA. If a CA is given, only that CA is trusted, matching `AuthenticationConfiguration`. TLS ≥ 1.2.

**Rationale**: Dial-time checks on the resolved address are the only reliable defence against rebinding and redirects to internal addresses, and SC-005 requires zero successful fetches to loopback/link-local/private destinations that weren't allowed.

**Alternatives considered**:
- Resolve-then-check before `http.Get`. Rejected: TOCTOU with DNS rebinding.
- Host-name-only allow-lists. Rejected: public names can resolve to private IPs.

---

## R8. Result reuse within the latency budget (FR-020, SC-003)

**Decision**: There is no identity cache. Every token is parsed, its signature verified and its time window checked on every request that isn't served by the generic `tokencache` (R4), which only matches the byte-identical token. The only reuse is the **CEL evaluation result** (claim validation rules + group/extra mappings):

- At compile time, an AST walk over each expression collects the top-level `claims.<name>` / `claims["literal"]` selections. If any expression uses `claims` in any other way (non-constant index, passed whole to a function, iteration via `claims.map`/`all`/`exists` over keys), the federation is marked non-reusable and its expressions are always evaluated. Federations with no expressions (only `claim`/`requiredValue` forms) need no reuse.
- Cache key: `sha256(federation UID ‖ federation resourceVersion ‖ ServiceAccount UID ‖ ServiceAccount resourceVersion ‖ canonical JSON of the referenced claims)`. Including the resourceVersions means any federation, ServiceAccount or consent change makes old entries unreachable (FR-020). They age out of a bounded LRU (`k8s.io/utils/lru`, default 10 000 entries). An informer event also purges entries for the changed federation UID right away.
- Entry TTL: `min(reuseMaxLifetime (default 15m), token exp - now)`.
- The cached value is the evaluation output (groups, extra, rule pass/fail with message). It is used only after the current token's signature and time window have been verified, and only for the federation and ServiceAccount state in the key.

**Latency estimate per federated request (single candidate)**: base64 + JSON decode of header and claims ≈ 10-20 µs; RS256 verify (2048-bit) ≈ 30-60 µs, ES256 ≈ 60-120 µs; index and lister lookups < 5 µs; CEL evaluation of typical mappings 50-300 µs on a miss, ~1 µs on a hit. That gives well under 1 ms p99 without reuse and keeps the PRD's 1.1 ms CEL figure off the hot path for repeated subjects. SC-003 (≤ 2 ms p99 at 1 000 rps) is validated by a Go benchmark (`BenchmarkAuthenticate` in `pkg/serviceaccount/federation`) and an integration load scenario (see quickstart). The benchmark is the gating check.

**Alternatives considered**:
- The PRD's `(iss, sub, aud, federation UID)` identity cache checked before signature verification. Rejected by the spec (forgery).
- Keying reuse on the full claims payload. Rejected: fresh CI tokens differ in `jti`/`iat`/`exp`, so the hit rate would be about zero.

---

## R9. Revocation within 60 seconds (FR-019, FR-021, SC-002)

**Decision**: The authenticator reads federations and ServiceAccounts from shared informers over the kube-apiserver loopback client. Federations come from a new informer for `authentication.k8s.io/v1alpha1`; ServiceAccounts come from the existing versioned informer factory already used by the ServiceAccount authenticator (`pkg/kubeapiserver/options/authentication.go:709`). The informers are started in a `PostStartHook` named `start-workload-identity-federation-authenticator`. The authenticator returns `false` (no match) until both have synced, and a readiness check `workload-identity-federation` reports not ready until then. Revocation latency is informer propagation (sub-second normally) plus the generic token cache TTL (≤ 10 s by default).

If an informer's watch has been broken and not re-established for more than 30 s (tracked via the reflector's last-sync timestamp), federated authentication **fails closed** for that process until it resyncs. Without this, a partitioned API server could keep honouring a deleted federation beyond 60 s. **(confirm at KEP)**

There is no grace period for deleted ServiceAccounts (FR-021). A recreated ServiceAccount is resolved by name and gets its new UID automatically (Story 2 scenario 3).

**Alternatives considered**: Live GETs on every request. Rejected for latency (SC-003) and etcd load.

---

## R10. Operator settings (FR-031)

**Decision**: A new configuration kind `WorkloadIdentityFederationConfiguration` in `apiserver.config.k8s.io/v1alpha1`. Internal types go in `staging/src/k8s.io/apiserver/pkg/apis/apiserver/types.go`, external in `.../v1alpha1/types.go`, validation in `.../validation`. It's loaded from a new kube-apiserver flag `--workload-identity-federation-config-file`, registered in `pkg/kubeapiserver/options/authentication.go` and only valid when the gate is enabled. Without the file, all defaults apply. The file is read at startup. Hot reload is deferred: the spec only requires that *federation* changes need no restart.

| Setting | Field | Default |
|---|---|---|
| Per-namespace federation limit | `maxFederationsPerNamespace` | 50 |
| Max token lifetime | `maxTokenLifetime` | `24h` |
| Allowed mapped-group prefixes | `allowedGroupPrefixes` | `[]` (group mapping disabled) |
| Reserved issuers | `reservedIssuers` | `[]` (plus `--service-account-issuer` values, always) |
| Destination policy | `issuerDestinationPolicy` | R7 defaults |
| Distinct issuer cap | `maxIssuers` | 200 |
| Max reuse lifetime | `maxResultReuseLifetime` | `15m` |

The spec gives no default for the distinct-issuer cap. 200 covers the largest design partner described (one CI issuer per team at 140 clusters × a handful of issuers) with headroom, and bounds outbound fetches to about 200 × 2 documents per 10 min per API server.

Validation of the config: `allowedGroupPrefixes` entries must be non-empty and must not start with `system:`. `maxTokenLifetime` must be in (0, 7d]. `maxFederationsPerNamespace` must be in [1, 10 000].

**Rationale**: The settings include structured policy (CIDRs, hosts), which doesn't fit flags. A separate kind avoids adding alpha fields to the GA `AuthenticationConfiguration` v1 type, which would need lossy conversions.

**Alternatives considered**:
- Seven separate flags. Rejected: no structure for the destination policy.
- A stanza in `AuthenticationConfiguration`. Rejected: v1 is GA. Revisit at beta.

The registry strategy (R3, plus static checks for reserved issuers, group prefixes and the per-namespace limit) and the authenticator both get the parsed config from `pkg/controlplane/apiserver` options plumbing. The per-namespace limit is checked in `PrepareForCreate`/`Validate` against the federation lister. Concurrent creates can overshoot by the number of in-flight creates. That's acceptable for alpha and documented. Hard enforcement could use ResourceQuota object count (`count/workloadidentityfederations.authentication.k8s.io`), which works automatically for built-in resources, and the documentation recommends it for strict limits.

---

## R11. Distinct issuer cap assignment (FR-025)

**Decision**: Issuer combinations are admitted to the fetch cache in order of their oldest federation's `creationTimestamp`, then namespace/name. Federations whose combination falls beyond `maxIssuers` get `IssuerReady=False`, reason `IssuerLimitExceeded`, message `cluster limit of 200 distinct issuers reached; ask the cluster operator to raise maxIssuers in the workload identity federation configuration`, and never authenticate. Ordering by age means a new namespace can't evict an existing team's issuer.

---

## R12. Status writers in HA control planes (FR-026 to FR-028)

**Decision**: Two writers, both inside kube-apiserver:

1. **Condition controller** (`pkg/controlplane/controller/workloadidentityfederation`), leader-elected with a `coordination.k8s.io/v1` Lease `kube-system/workload-identity-federation-status-controller` via `k8s.io/client-go/tools/leaderelection`. It owns `IssuerReady` (from the leader's `issuer.Cache` diagnostics), `ServiceAccountFound` (from informers) and `observedGeneration`. Only one API server writes these, so the conditions don't flap between API servers with slightly different views. It uses server-side apply with field manager `workload-identity-federation-status-controller` and writes only when the result differs from what's stored.
2. **Observation flusher** (`pkg/serviceaccount/federation/status.go`), run on **every** API server. It batches recent subjects and the `Ambiguous` / authentication-time rejections (disallowed group, FR-008) seen locally. Every 30 s (± jitter), per federation with pending observations, it does one read-merge-write status update with optimistic concurrency: merge recent subjects by `subject`, keep the max `lastSeen`, truncate to the 20 newest; on conflict, drop the attempt and retry next tick. `Ambiguous` is set `True` while conflicts are observed and cleared by the condition controller after 10 minutes without new observations.

**Interpretation (confirm at KEP)**: FR-028's "at most once per 30 seconds per federation" is implemented as at most once per 30 s per federation **per API server**. Write volume is then bounded by the number of API servers, not by request rate, which is the intent stated in the edge case. Coordinating a single writer across API servers would need an inter-server channel that doesn't exist.

**Alternatives considered**:
- A controller in kube-controller-manager. Rejected: it doesn't see authentication events or the API server's fetch results.
- Every API server writing every condition. Rejected: flapping.

---

## R13. Subject pattern grammar (FR-004)

**Decision**: A pattern is valid iff it's non-empty, ≤ 512 bytes, contains no control characters, and either contains no `*` (exact match) or contains exactly one `*` as the last byte, preceded by `:` or `/`, with a non-empty prefix before that delimiter. Matching is byte-wise `==` or `strings.HasPrefix`. The validation message gives the rule and a corrected example, e.g.:
`spec.subjects[0]: Invalid value: "repo:vantor/claims-api*": a prefix pattern must end with ":*" or "/*" so it cannot match other names that share the prefix; for example "repo:vantor/claims-api:*"`.

Limits: at most 64 subjects and 16 audiences per federation. Audiences must be non-empty and ≤ 512 bytes.

---

## R14. Ambiguity resolution (FR-015)

**Decision**: An identity is `(saNamespace, saName, saUID, sorted mapped groups, mapped extra without the federation key)`. If all fully passing federations produce equal identities, authentication succeeds and `authentication.k8s.io/federation` names the oldest (creationTimestamp, then namespace/name). Otherwise it fails with an error (not `false`). Each conflicting federation records an `Ambiguous` observation with the **count** of other conflicting federations only, plus the recommendation `set a distinct spec.audiences value for this federation and request tokens for that audience`. Other federations' namespaces and names are never written to status. Operators get full references from the API server log at `klog.V(2)`. The rejected request's audit event carries an annotation `authentication.k8s.io/workload-identity-federation-ambiguous: "<count>"`, but no references.

---

## R15. Group/extra mapping policy (FR-008, FR-009)

**Decision**:
- At create/update: reject a `groups` mapping when `allowedGroupPrefixes` is empty, naming the setting. Reject `claim`+`prefix` mappings whose prefix doesn't start with an allowed prefix, or that starts with `system:`. For `expression` mappings the output can't be checked statically, so they're accepted at create time and checked at authentication time.
- At authentication: every produced group must start with an allowed prefix and must not start with `system:`, otherwise the token is rejected. The federation records the disallowed group value (truncated to 256 bytes, as Story 6 scenario 2 asks for) and why it was disallowed (`starts with system:` or `outside allowedGroupPrefixes`). The value comes from this federation's own issuer, so showing it to namespace viewers discloses nothing beyond that issuer. This is surfaced through a fourth condition, `MappingValid=False`, reason `DisallowedGroup`. FR-008 only requires that "the reason [is] reported in the federation's status", and a separate condition keeps `IssuerReady` about the issuer. **(confirm at KEP)** If the config's prefixes shrink after creation, the same runtime check applies.
- Extra keys reuse `validateClaimMappings` rules (domain-prefixed, lowercase, no `k8s.io`/`kubernetes.io` domains). That already covers `authentication.k8s.io/federation` and `authentication.kubernetes.io/credential-id`.
- Username and UID mapping fields don't exist in the API (FR-007).

---

## R16. Reserved issuers (FR-012)

**Decision**: The strategy rejects `spec.issuer.url` equal to any `--service-account-issuer` value (all of them, not just the first) or any `reservedIssuers` entry, with message `issuer "<url>" is reserved by the cluster operator and cannot be used in a WorkloadIdentityFederation`. The authenticator checks the same set again at index build time, in case the configuration changed after the federation was created, and reports `IssuerReady=False`, reason `IssuerReserved`.

---

## R17. Feature gate

**Decision**: `WorkloadIdentityFederation` in `pkg/features/kube_features.go`, `{Version: 1.39, Default: false, PreRelease: Alpha}`. It's added to `defaultKubernetesFeatureGateDependencies` with an empty dependency list. Structured authentication configuration, whose CEL environment this reuses, has graduated and its gate has been removed, so there's nothing to depend on. `test/compatibility_lifecycle/reference/versioned_feature_list.yaml` is regenerated with `hack/update-featuregates.sh`.

---

## R18. Metrics (FR-032)

**Decision**: `k8s.io/component-base/metrics`, stability `ALPHA`, subsystem `apiserver_authentication_workload_identity_federation`:

- `attempts_total{result}` where result ∈ `success|no_match|invalid|ambiguous|rejected_mapping|unavailable`. "Reused" is tracked separately because it's orthogonal to the outcome.
- `evaluation_reuse_total{result}` ∈ `hit|miss|not_reusable`
- `evaluation_reuse_entries` (gauge)
- `issuer_fetches_total{document, result}`, document ∈ `discovery|jwks`, result ∈ `success|http_error|not_json|invalid_document|issuer_mismatch|no_usable_keys|destination_denied|dns_error|connection_error|tls_error|timeout|too_large|rate_limited`
- `issuer_fetch_duration_seconds{document}` (histogram)
- `issuers` (gauge, admitted distinct issuers)

No issuer URL, hash, namespace, name or subject labels. Issuer URLs are chosen by namespace admins and would be unbounded. The existing OIDC metrics label by issuer hash because operators control those.

---

## R19. kubectl (FR-029)

**Decision**:
- `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go`, registered in `create.go`, with alias `wif`. Flags as in FR-029. `--issuer=github` expands to `https://token.actions.githubusercontent.com` and `--issuer=gitlab` to `https://gitlab.com`. `--subject` is required (cobra `MarkFlagRequired` plus a `Validate()` message: `at least one --subject is required; accepting any subject would let any repository using this issuer authenticate`). Supports `--dry-run`, `-o`, `--field-manager` like the other create subcommands.
- Describer in `staging/src/k8s.io/kubectl/pkg/describe/describe.go` for `authentication.k8s.io/WorkloadIdentityFederation`: spec, all conditions with reason/message/last transition, recent subjects table.
- Printer columns in `pkg/printers/internalversion/printers.go`: `NAME, ISSUER, SERVICE ACCOUNT, READY, AGE`.

`kubectl auth whoami` already prints extra, so no change is needed (Story 3 scenario 6).

---

## R20. RBAC defaults (FR-030)

**Decision**: In `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`, add `workloadidentityfederations` (group `authentication.k8s.io`) to the `admin` aggregate's write rules (`create, update, patch, delete, deletecollection`) and read rules (`get, list, watch`) for `admin`, `edit`, `view`. `edit` gets read only, per FR-030. Add `get, list, watch` on `workloadidentityfederations` and `update, patch` on `workloadidentityfederations/status` to the `system:kube-apiserver`-loopback path. kube-apiserver uses the privileged loopback client, so no new ClusterRole is needed. Regenerate `testdata/cluster-roles.yaml` via the bootstrap policy test's update mode. The rules are added unconditionally: RBAC rules for unserved resources are harmless, and gating them would make bootstrap policy depend on the gate.

---

## R21. Testing strategy

| Layer | Location | Covers |
|---|---|---|
| Unit: validation | `pkg/apis/authentication/validation/validation_test.go` | FR-002 to FR-005, FR-007 to FR-012, subject grammar, mapping policy |
| Unit: strategy/authz | `pkg/registry/authentication/workloadidentityfederation/strategy_test.go`, `authz_test.go` | FR-006, reserved issuers, per-namespace limit, status reset on spec update |
| Unit: authenticator | `pkg/serviceaccount/federation/*_test.go` | FR-013 to FR-021, forgery (SC-005), ambiguity, reuse invalidation, gate-off |
| Unit: issuer | `pkg/serviceaccount/federation/issuer/*_test.go` | FR-022 to FR-026, destination policy incl. rebinding, redirects, IPv4-mapped IPv6, size/time limits, rate-limiter refusal |
| Benchmark | `pkg/serviceaccount/federation/authenticator_test.go` `BenchmarkAuthenticate` | SC-003 |
| Staging refactor | existing `staging/.../oidc/oidc_test.go`, new `ClaimsEvaluator` tests, `apiserver/validation` tests | no behaviour change |
| Integration | `test/integration/auth/workloadidentityfederation_test.go` | Stories 1-7 end to end with an in-process TLS issuer (`httptest.NewTLSServer`) whose resolved address is explicitly allowed by test config; revocation timing; TokenReview; SelfSubjectReview; audit |
| etcd storage | `test/integration/etcd/data.go` | storage round trip |
| e2e | `test/e2e/auth/workload_identity_federation.go`, `[Feature:WorkloadIdentityFederation]` `[FeatureGate:WorkloadIdentityFederation]` `[Alpha]` | Story 1, 2 and 5 against a real cluster using a second ServiceAccount issuer served by agnhost |
| kubectl | `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation_test.go`, describe tests | FR-029 |

Integration tests for egress use the test-only allow of `127.0.0.1/32` through the config file, since `httptest` binds to loopback. That's itself a check that the allow-list works.
