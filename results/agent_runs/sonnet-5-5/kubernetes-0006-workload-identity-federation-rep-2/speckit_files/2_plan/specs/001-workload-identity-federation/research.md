# Phase 0 Research: Namespaced Workload Identity Federation

No `NEEDS CLARIFICATION` markers remained in the spec. The items below are design unknowns it deferred to planning, each with a decision made without a reviewer.

## R-1 Where the authenticator lives and how it is wired

- **Decision**: New package `pkg/kubeapiserver/authenticator/federation`. In `Config.New` (`pkg/kubeapiserver/authenticator/config.go`) it is appended after every existing token authenticator, including the webhook, when the gate is on. `BuiltInAuthenticationOptions.ApplyTo` already receives `versionedInformer` and `extclient`, so it builds the WIF/ServiceAccount listers and the status client there.
- **Rationale**: FR-009 requires operator authenticators to win. The union stops at the first success, so being last guarantees it. TokenReview and `kubectl auth whoami` use the same `authInfo.Authenticator`, giving FR-017 for free. The built-in ServiceAccount authenticator rejects federated tokens because their `iss` is not in `ServiceAccountIssuers`. FR-016 forbids the one case where that could differ.
- **Alternatives**: Put it in `k8s.io/apiserver` (rejected: needs kube informers and feature gates; staging must not import `k8s.io/kubernetes`). Make it a webhook (rejected: extra hop, cannot meet 2 ms).
- **Open point for implementation**: TokenReview defaults `spec.audiences` to the API audiences, and federated tokens carry `kubernetes.io/workload-identity` or team audiences. The authenticator returns `Response.Audiences` set to the matched token audiences, so the TokenReview audience intersection works. A test pins this.

## R-2 Reusing OIDC verification and claim mapping

- **Decision**: Extract from `jwtAuthenticator.AuthenticateToken` (`staging/.../token/oidc/oidc.go`) an exported claims-mapper type that takes parsed claims plus a compiled `apiserver.JWTAuthenticator`-style mapping config. It covers CEL group/extra mapping, claim validation rules and credential-ID extraction. `jwtAuthenticator` is refactored to call it, with its test suite unchanged. Username and UID mapping are not exposed to WIF (FR-006). Config validation for mapping and rule expressions is exported from `staging/.../apis/apiserver/validation` and called from WIF validation.
- **Rationale**: FR-006/007 demand identical syntax and semantics. Copying 1,400 lines of CEL plumbing would drift. SC-007 is protected by the existing oidc tests.
- **Alternatives**: Synthesise a `JWTAuthenticator` per federation and run the stock authenticator (rejected: it forces username mapping, has no audience-list-per-federation and no subject matching, and gives no per-federation status).

## R-3 Verification on every request, and what may be cached

- **Decision**: Per request: (1) parse the unverified `iss` (existing `untrustedIssuer`) and look up the issuer in the manager. An unknown issuer returns "no opinion" with no outbound call. (2) Verify the signature against the shared key set, then `exp`/`nbf`/`iat` with 60 s skew. (3) For candidate federations in the order creation time, namespace, name, check audience, subject, consent, ServiceAccount existence and rules. First pass wins. The only cache stores the mapped groups/extra and rule outcome, keyed on `(federation UID, federation generation, sha256(payload))`, with TTL `min(--…-cache-ttl, exp − now)`. It is read only after step 2 succeeded.
- **Rationale**: This is deviation 1 in the spec. Signature checks cost tens of microseconds for RS256/ES256, far under budget, so the cache is a CPU optimisation for CEL only. Keying on the whole payload hash means any changed claim is a miss. Keying on generation drops entries on spec change (FR-018, FR-020).
- **Alternatives**: PRD cache on `(iss, sub, aud, fed)` (rejected: forgeable). Cache of verified token hashes (rejected: useless with distinct tokens per request, SC-003).

## R-4 Revocation within 60 s

- **Decision**: Do not cache ServiceAccount lookups, consent or federation spec outside the informers. Each request reads the WIF lister (indexed by issuer URL), the ServiceAccount lister, and the consent annotation. The ServiceAccount UID in the response comes from the lister, never from a cache, so recreation yields the new UID (US2 s3). Revocation latency is the informer watch lag; the 60 s bound has a large margin. The mapping cache only holds data whose key already contains the federation generation.
- **Rationale**: Simplest design that makes revocation a non-event. Lister reads are in-memory map lookups.
- **Alternatives**: Event-driven cache invalidation (rejected: needless complexity, and a missed event would break revocation).

## R-5 Meeting the 2 ms p99 target

- **Decision**: Budget: JWT parse and verify (<0.3 ms for RS256 2048), lister lookups and subject match (<0.05 ms), CEL mapping on a miss (<0.5 ms for typical rules, measured at ~1.1 ms in the PRD for verification plus mapping). Add `BenchmarkFederatedAuthenticate` with distinct tokens (varying `jti`/`exp`) at 1,000 req/s in parallel, and report p99. Compile CEL programs once per federation generation and share the compiled env across the same issuer. If p99 exceeds 2 ms, the fallback is to key the mapping cache on the hash of only the claims referenced by the expressions (requires static analysis; not planned for alpha unless the benchmark demands it).
- **Rationale**: FR-019 says the target is "proven in planning" and the spec retained it as a requirement. The plan makes proof a gating test instead of an assertion.

## R-6 Shared issuer manager and fetching

- **Decision**: `issuer.Manager` holds `map[issuerKey]*entry`, with `issuerKey = (url, discoveryURL, sha256(CA))`. Federations with the same issuer URL but different discovery URL or CA therefore get separate entries (a different CA could return different keys, so sharing would be unsafe). Entries are ref-counted by the WIF informer handlers. Each entry runs go-oidc discovery plus `RemoteKeySet`, refreshes every 10 min, and rate-limits unknown-`kid` refreshes with a token bucket (reusing the `rateLimitedRoundTripper` approach in `oidc.go`). Response bodies are read through `io.LimitReader` (1 MiB for discovery and JWKS). Previously fetched keys stay usable after a failed refresh.
- **Rationale**: FR-019/021 and the edge case on unknown-key floods. Without CA/discovery in the key, one admin could poison keys for others sharing a URL.
- **Alternatives**: Key by URL only (rejected, as above).

## R-7 Issuer host policy (SSRF)

- **Decision**: A custom `net.Dialer.Control`/`DialContext` wrapper resolves the host, checks every resolved IP against the deny set (loopback, link-local including 169.254.169.254/fd00:ec2::254, unspecified, and operator-added CIDRs), then dials the checked IP. This closes the DNS-rebinding gap. `CheckRedirect` allows `https` only and re-applies the policy to the new host (FR-022). In-cluster Service-name hosts (`*.svc`, `*.svc.<domain>`) are denied unless `--workload-identity-federation-allow-cluster-services`. When allowed they use the cluster network path; other issuers use the API server network, as in the cluster authentication config (FR-021). With the egress selector present, the existing `egressLookupForType` logic is reused for the cluster path.
- **Rationale**: Checking only the hostname string is bypassable. Checking at dial time is the standard fix.
- **Alternatives**: Allow-list of issuers (rejected: operators asked for deny rules and a self-service default). Policy checked only at admission (rejected: DNS can change).

## R-8 Failure text in `IssuerReady`

- **Decision**: The fetcher wraps its HTTP client in a recorder that captures URL, status and up to the first 1 KiB of the body of the last failed response. A body is surfaced only if the final response host passed the policy. It is sanitised by replacing control characters, collapsing whitespace, and valid-UTF-8-truncating, with HTML left as plain text, never interpreted. The message is `fetching <url>: HTTP <code>: <excerpt>`, or the dial/TLS error text. The policy refusal states the rule that matched.
- **Rationale**: FR-023, SC-005, and it keeps the SSRF read-back channel small.

## R-9 Status writing from multiple API servers

- **Decision**: A controller started by a post-start hook, running on every API server, watches WIF objects and the issuer manager's results. It patches the `status` subresource only if the computed conditions differ. Messages are deterministic (no timestamps), so HA servers converge and stop writing. `lastTransitionTime` is preserved when the status value is unchanged. `recentSubjects` is accumulated in memory per federation, flushed at most once per 30 s per federation, and only when the set of subjects changed or an entry's `lastSeen` aged by more than 5 minutes. It is capped at 20 entries, newest first, and merged with the stored list using max(lastSeen). Conflicts use `RetryOnConflict`.
- **Rationale**: FR-025 and avoiding one write per request. A leader election would add a dependency on the lease machinery in the apiserver for little gain. Status writes are idempotent, so duplicates are harmless.
- **Alternatives**: Leader-elected controller (rejected for alpha). Putting recent subjects in an in-memory-only endpoint (rejected: spec wants it in `kubectl describe`).

## R-10 Cross-namespace consent

- **Decision**: Annotation on the ServiceAccount: `authentication.k8s.io/allowed-federations: "<namespace>/<name>[,<namespace>/<name>...]"`. Exact matches only, no wildcards. It needs no API change, and writing it requires `update/patch serviceaccounts` in the target namespace, which is the permission the spec asks for. Cross-namespace = `serviceAccountRef.namespace` set and different from the federation namespace. Missing consent is reported as condition `ConsentGranted=False` (type chosen to complement `IssuerReady` and `ServiceAccountFound`), evaluated by the status controller from the ServiceAccount lister, and in the authenticator on every request.
- **Rationale**: FR-015, SC-006. An annotation is the lightest namespace-local marker and costs nothing in the Pod/SA schema. The risk that annotation-writers can also write other annotations is acceptable, as the same persons can already run workloads as that ServiceAccount.
- **Alternatives**: A new SA field (rejected: core API change for alpha). A RoleBinding-style object in the target namespace (rejected: another resource for the same effect).

## R-11 Group and extra mapping policy

- **Decision**: Static validation at admission: reject literal-determinable `system:` groups or groups outside the allow-list (when the mapping is a claim + prefix, the prefix is checked; for CEL, only constant-folded results are checked). Runtime: every mapped group is re-checked and a violation fails authentication (FR-013, US6 s2). Extra keys are checked against reserved domains (`*.kubernetes.io`, `*.k8s.io`) at admission when static, at runtime otherwise. Federation and credential-ID extras are set after mapping and overwrite the keys. With no `--…-allowed-group-prefixes`, any `claimMappings.groups` is rejected at admission.
- **Rationale**: FR-013, with defence in depth, as admission cannot decide CEL outputs.

## R-12 Admission limit and validation

- **Decision**: Per-namespace limit enforced in the registry `BeginCreate`/ `Validate` using a count from the storage (a `List` with limit; cheap at ≤50) and not a ResourceQuota. Other validation in `pkg/apis/authentication/validation`: https URL, subjects grammar (`*` only as the last char; a bare `*` allowed; no empty entries; max 64), DNS-label SA name, ≤16 audiences, PEM parse of `certificateAuthority`, CEL compile through the exported validators, and `ratcheting` for updates.
- **Rationale**: FR-008. A racing create could exceed the limit by a small margin; noted as acceptable for alpha.

## R-13 CLI, RBAC, docs

- **Decision**: `kubectl create workloadidentityfederation` (alias `wif`) in `staging/.../kubectl/pkg/cmd/create`, with `--issuer github|gitlab|<URL>`, `--service-account [ns/]name`, repeatable `--subject` and `--audience`, `--dry-run` and `--output`. `github` maps to `https://token.actions.githubusercontent.com`, `gitlab` to `https://gitlab.com`. A describer is added to `describe.go`, and printing columns are defined in the registry table convertor. RBAC bootstrap policy: `admin` gets verbs `create,update,patch,delete`; `admin`, `edit`, `view` get `get,list,watch` (FR-028), on `workloadidentityfederations` and read-only on `workloadidentityfederations/status` for describe. Golden files under `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata` are regenerated by the repo's update script.
- **Rationale**: The spec's explicit FR-026/028. Self-hosted GitLab uses `--issuer <URL>`.

## R-14 Metrics

- **Decision**: Register through `k8s.io/component-base/metrics` with `ALPHA` stability, in `pkg/kubeapiserver/authenticator/federation/metrics.go`, using the names from FR-024. Labels and buckets are in [contracts/metrics.md](contracts/metrics.md). Label values never carry subject or token data, and the issuer label uses the URL only (bounded by federations).
- **Rationale**: Cardinality control and consistency with `oidc/metrics.go`.

## R-15 Feature gate and downgrade

- **Decision**: `WorkloadIdentityFederation` is `Alpha` since 1.38, `Default: false`, registered in `pkg/features/kube_features.go` and the versioned gate list. The storage provider adds the resource only when the gate and the runtime-config `authentication.k8s.io/v1alpha1` are on. The authenticator is not constructed when the gate is off. The authentication storage provider serves only v1 and v1beta1 today, so a `v1alpha1Storage` map is added and the group's v1alpha1 version is registered only when the gate is on. A test asserts existing discovery output is unchanged with the gate off.
- **Rationale**: FR-001, SC-007, downgrade stored objects ignored (spec assumptions).
