# Research: Namespaced Workload Identity Federation

**Feature**: `001-workload-identity-federation` | **Date**: 2026-12-13 | **Plan**: [plan.md](./plan.md)

Each section resolves one unknown from the plan's Technical Context. No clarifications could be requested; every decision below was made from the spec, the existing code, and Kubernetes API conventions. Where the spec left an explicit choice to planning, the decision is marked **[spec-delegated]**.

Code references are to this checkout (base `d576041686e`, `DefaultKubeBinaryVersion = "1.38"`).

---

## R1. Where federation sits in the authentication chain

**Decision**: Add the federation authenticator to `pkg/kubeapiserver/authenticator/config.go` as a **separate step after the cached token union**:

```text
bearertoken.New( tokenunion.New( tokencache.New(existingUnion, ...), audienceAgnostic(federationAuth) ) )
```

The same composed token authenticator also feeds `websocket.NewProtocolAuthenticator`. Federation is never placed inside `tokencache.New(...)`.

**Rationale**:
- FR-013: federation runs only when every operator-configured and built-in authenticator (token file, legacy and bound SA tokens, bootstrap tokens, `jwt[]`, webhook) has declined. Putting it last in a union gives exactly that.
- FR-016: the existing `staging/src/k8s.io/apiserver/pkg/authentication/token/cache/cached_token_authenticator.go` caches successes for a fixed `successTTL` and **does not cap entries at the token's `exp`**, and nothing invalidates it on revocation. If federation sat inside it, a token that expires in 2 s could still be served from cache for the whole success TTL (`Config.TokenSuccessCacheTTL`, 10 s in kube-apiserver). Keeping federation outside that cache, with its own cache (R6), lets us enforce `exp` and revocation exactly.
- TokenReview (`pkg/registry/authentication/tokenreview`) and SelfSubjectReview already go through this request authenticator, so FR-020 needs no extra wiring.

**Alternatives considered**:
- *Inside the cached union, after the webhook*: rejected because of the `exp`/revocation gap above.
- *As another `jwt[]` entry built dynamically*: rejected. `jwt[]` uses `tokenunion.NewFailOnError` and needs unique issuers (FR-002 says federation issuers are not unique). It would also mix tenant-owned config into operator-owned config.

---

## R2. Reusing the structured-authentication JWT verifier

**Decision**: Build each federation's verifier with the existing OIDC plugin (`staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc`). Use the existing `Options.KeySet` path for synchronous initialization, passing the **shared key set for that issuer configuration** (R4). Add one new opt-in field, `Options.WorkloadIdentityFederation bool`. When it is true:

1. Distributed claims (`_claim_sources`) are not resolved. The resolver would otherwise make outbound HTTP requests to URLs chosen by the *token*, an SSRF channel outside the issuer network policy.
2. Time claims are strict: `exp` is required, and `exp`, `nbf` and `iat` are checked with a fixed 60 s skew (FR-015). `oidc.Config.SkipExpiryCheck` is set so go-oidc's checks (no skew on `exp`, 5 min leeway on `nbf`, `iat` not checked) don't apply. The plugin does its own checks from the verified payload.
3. The per-issuer `instrumentedAuthenticator` wrapper and the `jwt_issuer_hash` metrics are skipped, so tenant-chosen issuers don't add metric cardinality (FR-036). Federation has its own metrics (R11).
4. Validation is done by a new exported `apiservervalidation.CompileAndValidateWorkloadIdentityFederationJWT(compiler, api.JWTAuthenticator, fldPath)`. It shares the issuer, audience, claim-validation-rule and claim-mapping logic with `CompileAndValidateJWTAuthenticator`, except that: the username/uid mappings are synthesized rather than user-provided, `userValidationRules` must be empty, and `disallowedIssuers` is empty. The last point is because the edge case "Token issued by this cluster's own ServiceAccount issuer" is explicitly allowed.

The federation spec is converted to an internal `k8s.io/apiserver/pkg/apis/apiserver.JWTAuthenticator` with `claimMappings.username = {claim: "sub", prefix: ""}`. That username is discarded: the final identity is replaced by the ServiceAccount identity (R7).

**Rationale**: FR-009 and FR-010 require "the same semantics, expression environment and validation" as structured authentication configuration. Reusing the same code is the only reliable way to get that. The KeySet option already exists for exactly this kind of synchronous use.

**Alternatives considered**:
- *A fresh verifier in `pkg/` using go-jose and `authenticationcel` directly*: duplicates claim-mapping, CEL and audience logic, and the two would drift.
- *Several new exported option fields (one per behaviour)*: more API surface in a staging package for a single caller. One mode flag documents the intent.

---

## R3. Issuer fetching, SSRF controls, and status classification (FR-021 – FR-029)

**Decision**: New package `pkg/kubeapiserver/authenticator/federation/issuer`. It owns HTTP fetching end to end and **does not use `oidc.NewProvider` or `oidc.NewRemoteKeySet`**.

- **Transport stack** (bottom to top):
  1. Dialer: for hosts ending in `.svc` or `.svc.cluster.local`, use the egress selector `Cluster` dialer (`egressselector.Lookup`, as `egressSelectorType: cluster` does). Otherwise use a `net.Dialer` whose `Control` hook checks the **resolved IP of each connection** against the issuer network policy. This handles DNS rebinding and covers every redirect hop, because each hop opens a new connection or reuses one that was already checked.
  2. For `.svc` destinations the IP isn't visible locally (konnectivity resolves remotely), so the policy is checked against the **hostname** (`allowedHostSuffixes`, R5). The default policy allows no `.svc` hosts.
  3. `tls.Config{RootCAs: <federation CA or system roots>}` (FR-023). TLS 1.2 minimum, the `net.SetTransportDefaults` defaults, no proxy from the environment. The API server's `HTTPS_PROXY` must not route tenant fetches.
  4. A size-limiting body wrapper: discovery documents and JWKS are capped at 512 KiB each, and going over is a classified error (`ResponseTooLarge`).
  5. An observer round-tripper that records, per fetch: requested URL, final URL, HTTP status, `Content-Type`, and the classified reason. **The body is never copied into the observation.**
- **Client**: `http.Client{Timeout: 10s, CheckRedirect: f}`. `f` refuses non-`https` targets and more than 10 hops (FR-024); the dialer enforces the destination policy for each hop.
- **Discovery**: GET the discovery URL, or `<issuer>/.well-known/openid-configuration`. Require a 2xx status, a JSON content type (or JSON that parses), `issuer` equal to the configured issuer URL, and an `https` `jwks_uri`. Then GET `jwks_uri` and parse it with go-jose.
- **Classified reasons** (stable `Reason` strings for `IssuerReady=False`): `DNSFailure`, `ConnectionRefused`, `Timeout`, `TLSVerificationFailed`, `DestinationNotPermitted`, `RedirectNotPermitted`, `TooManyRedirects`, `NonSuccessStatus`, `ResponseNotJSON`, `ResponseTooLarge`, `DiscoveryIssuerMismatch`, `MissingJWKSURI`, `InvalidKeySet`, `NoUsableKeys`. Messages are built only from the observation fields (FR-027, FR-028). Raw errors go to the API server log at `klog.V(4)`, which is what spec assumption "Debug output (S4)" refers to.

**Rationale**: go-oidc puts response bodies into its error strings (`"%s: %s"` with status and body in both discovery and key-fetch failures). Any design that surfaces go-oidc errors would break FR-028. Owning the fetch is also the only way to apply a per-hop destination check.

**Alternatives considered**:
- *Wrap go-oidc and sanitize error strings*: fragile, and still fetches through a client we don't fully control.
- *Policy check on the hostname via DNS lookup before dialing*: vulnerable to DNS rebinding (TOCTOU). The `Control` hook checks the address actually connected to.

---

## R4. Shared key sets and refresh

**Decision**: An `issuer.Manager` keeps one entry per distinct **issuer configuration key** `sha256(url ‖ discoveryURL ‖ caPEM)` (FR-022). Each entry holds:
- a fetch loop that runs every 10 min (FR-021) with jitter, and on start when the first federation using the configuration appears. The loop stops when no federation uses it.
- a `KeySet` that implements `oidc.KeySet` (`VerifySignature(ctx, jwt) ([]byte, error)`). It verifies against cached keys. On an unknown `kid` it triggers at most one refresh, through a `rate.NewLimiter(0.1, 3)` with the **refuse, not queue** semantics of `rateLimitedRoundTripper` in `oidc.go` (the limiter behaviour from commit `85a87b21f80`). A refused refresh fails verification right away.
- the latest observation (R3). It fans out to the status writer for every federation that references the key.

Federations with different configurations never share an entry. That covers the "malicious discovery URL claiming a public issuer" edge case: `evil`'s federation gets its own keys.

**Rationale**: `oidc.RemoteKeySet` refreshes only lazily, on verify misses. It has no periodic refresh, and its first verify after creation pays the fetch latency. Our own KeySet fetches eagerly, keeps the 10 min cadence, and keeps the existing limiter numbers ("existing per-issuer key-refresh rate limit").

**Alternatives considered**: recreating a `RemoteKeySet` every 10 min. That adds first-request latency and gives no hook for the observation.

---

## R5. Operator configuration surface (FR-012, FR-026, FR-037, FR-010)

**Decision**: Extend the structured `AuthenticationConfiguration` file (`--authentication-config`) with an optional `workloadIdentityFederation` stanza in internal, `v1alpha1`, `v1beta1` and `v1`. It is validated only when the `WorkloadIdentityFederation` gate is on, and rejected (field forbidden) when the gate is off. The `egressSelectorType` field set the precedent for adding a gated field to all served versions. The stanza is applied through the existing dynamic reload path (`authenticationConfigUpdater.updateAuthenticationConfig`), so operator changes need no restart (SC-001). Schema: [contracts/authentication-configuration.md](./contracts/authentication-configuration.md).

Fields: `maxFederationsPerNamespace` (default 50), `cacheTTL` (default 10s, max 5m; cache entries are also bounded by `exp` and dependency checks, R6), `issuerNetworkPolicy` (`allowedCIDRs`, `allowedHostSuffixes`; empty means public-only), `groupPrefixGrants` (`prefix`, `namespaces[]`).

The spec asks that limit errors name "the operator flag that controls it". The error names the config field path, `AuthenticationConfiguration.workloadIdentityFederation.maxFederationsPerNamespace`, and the `--authentication-config` flag.

When the gate is on and no stanza is present, the defaults apply (public-only, limit 50, TTL 10s, no group-prefix grants).

**Rationale**: It is a single operator-owned surface, already reloadable, with existing reload metrics (`apiserver_authentication_config_controller_*`). It also keeps the four related knobs together.

**Alternatives considered**:
- *Three or four new kube-apiserver flags*: no reload, and structured data (CIDRs, grants) in flags is awkward.
- *A cluster-scoped API object for policy*: makes the operator policy writable through the API, so anyone with RBAC on that object could widen fetch destinations or grant `oidc:` prefixes. That's a bigger trust surface than a file on the control plane host. Revisit for beta if managed-service operators ask for it.
- *Namespace label selector for group-prefix grants*: rejected. Some multi-tenancy tools let tenants edit namespace labels. Explicit namespace names can't be self-granted.

---

## R6. Caching without skipping verification (FR-015, FR-016, SC-006)

**Decision**: A federation-owned LRU (`k8s.io/utils/lru`, 10 000 entries by default) keyed by `HMAC-SHA256(randomKey, token)`. This matches how `tokencache` hashes keys, and the exact token bytes include the signature. Each entry stores the response plus its **dependencies**: federation UID and `generation`, ServiceAccount UID, and (for cross-namespace references) the grant's UID and `resourceVersion`. An entry is used only if:
- `now < min(insertTime + cacheTTL, token exp)`, and
- every dependency still matches the informer caches (constant-time map lookups).

Otherwise the token goes through full verification. There is no subject-, issuer- or audience-keyed cache. The S1 bypass can't happen: a forged token has different bytes, so it misses the cache and fails signature verification.

The cost model behind SC-006: about 50 µs RSA-2048 or about 80 µs ES256 verification, plus precompiled CEL. One verification per *keyset* per request even when several candidate federations share an issuer configuration (R8). At 1 000 RPS that's under 0.1 core per API server without the cache; the cache is a latency optimization, not something correctness depends on. A benchmark in the unit tests guards it.

**Alternatives considered**: relying on the global token cache (rejected in R1), or no cache. No cache would be acceptable, but FR-036 and FR-037 explicitly mention a cache TTL and a cache size metric.

---

## R7. Identity construction (FR-017, FR-018, FR-019)

**Decision**: After verification, subject and audience match, the grant check, and claim mapping, build the identity from the **live ServiceAccount from the informer** (`ServiceAccountLister`). The `serviceaccount.ServiceAccountInfo` helpers aren't used: they add pod and node extra keys, which FR-017 forbids.
- `Name = serviceaccount.MakeUsername(ns, name)`, `UID = string(sa.UID)`
- `Groups = serviceaccount.MakeGroupNames(ns)` (`system:serviceaccounts`, `system:serviceaccounts:<ns>`) + allowed mapped groups. `system:authenticated` is added by the existing `group.NewAuthenticatedGroupAdder`.
- `Extra["authentication.k8s.io/federation"] = ["<fed-ns>/<fed-name>"]`. `Extra[user.CredentialIDKey] = ["JTI=<jti>"]` when `jti` is present (same format as `getCredentialID` in `oidc.go`), plus mapped extra.
- ServiceAccount missing → no identity, and the `no_match`/`invalid` reason is recorded. A recreated SA is picked up through the informer with its new UID. No grace period (S6).

FR-018 holds by construction: the SA token authenticators accept only tokens signed by `--service-account-key-file`/external signer keys with `iss` in `--service-account-issuer`, and they run before federation (R1). An integration test asserts that a federated token (signed by a foreign key, even with `iss` equal to the cluster issuer) is never accepted by them.

---

## R8. Candidate selection and conflicts (FR-013, FR-014)

**Decision**: An in-memory index `issuerURL → []*compiledFederation`, rebuilt incrementally from the federation informer. Per request:
1. Read the untrusted `iss` (same parser as `untrustedIssuer`). No index entry → `(nil, false, nil)`, so the request falls through to anonymous, unchanged from today's behaviour.
2. **Prefilter** candidates on unverified `aud` and `sub`. This is safe because the prefilter only *removes* candidates; acceptance still needs full verification.
3. For each remaining candidate run full verification (signature once per shared keyset, memoized for the request), then time claims, the claim validation rules, mapping, the group-prefix check, the SA and grant checks.
4. Exactly one accepts → success. More than one → fail (`conflict` metric), and a conflict observation goes to every accepting federation's status, naming the others. Zero → `(nil, false, aggregatedErr)` with a non-sensitive error.

**Rationale**: matches FR-014 and S7. Conflicts are observed at authentication time because claim validation rules make "would accept" token-dependent. As an aid, validation also returns a **warning** when a new federation's issuer, effective audiences and subject patterns statically overlap with another federation in the *same* namespace. Cross-namespace overlap isn't reported in warnings: it would reveal another namespace's configuration to the creator.

---

## R9. Cross-namespace allowance shape [spec-delegated]

**Decision**: A separate namespaced resource, **`WorkloadIdentityFederationGrant`** (`authentication.k8s.io/v1alpha1`, short name `wifgrant`), created in the **ServiceAccount's** namespace: `spec.serviceAccountName` plus `spec.federations[]{namespace, name}`. Schema in [data-model.md](./data-model.md).

FR-007's credential check is enforced in a policy-based storage wrapper (precedent: `pkg/registry/rbac/rolebinding/policybased/storage.go`). On create, and on update when `serviceAccountName` or `federations` change, the requesting user must be authorized for `create` on `serviceaccounts/token` for that ServiceAccount in that namespace (the TokenRequest permission, i.e. "already able to obtain credentials"). The check runs against the *new* `serviceAccountName`, and on update also the old one. Delete only needs RBAC `delete`, because removing a grant only reduces access.

**Defense in depth (beyond spec)**: the same `serviceaccounts/token` check applies when creating or updating a `WorkloadIdentityFederation` whose ServiceAccount reference is in **its own namespace**. Without it, a custom role holding only `create workloadidentityfederations` could make the holder any ServiceAccount in that namespace. For cross-namespace references the grant is the consent, so the federation author doesn't need token permission in the target.

**Alternatives considered**:
- *Annotation or field on ServiceAccount*: `update serviceaccounts` is held by `edit`, and annotation edits can't carry an authorizer check without an admission plugin on core objects. Also, SA objects are commonly owned by GitOps tools that would prune unknown fields.
- *Admission plugin instead of storage wrapper*: works, but an always-on admission plugin for an alpha resource is more intrusive. The RBAC escalation precedent uses storage.

---

## R10. Status writing across multiple API servers (FR-027, FR-030, FR-031)

**Decision**: Every kube-apiserver runs an in-process **federation status writer**. It uses the loopback client as `system:apiserver` and writes only the `/status` subresource.
- *State-derived fields* (`IssuerReady`, `ServiceAccountFound`, `ServiceAccountAllowed`): written when the local computed value differs from what the informer shows. All API servers normally compute the same thing.
- *Observation fields* (`recentSubjects`, `Conflicting`, `ClaimMappingValid`): buffered in memory and flushed with a read-modify-write `UpdateStatus`, which merges recent subjects (top 20 by `lastSeen`) and uses resourceVersion preconditions. A writer **skips its flush** if `status.observationsUpdateTime` in the informer is under 60 s old, and retries later. Concurrent writers resolve through the 409 conflict: the loser re-reads, sees a fresh timestamp, and defers. That keeps it to roughly one observation write per federation per minute cluster-wide (FR-031, edge case "status write churn").
- `Conflicting` and `ClaimMappingValid=False` revert after 10 min with no new observation.

**Rationale**: No leader election is needed, and each API server's observations eventually reach status. Leader election would drop observations from non-leaders unless a forwarding channel were added.

**Alternatives considered**: a controller in kube-controller-manager. It would fetch issuers from a different network vantage point than the API server that verifies tokens, and it can't see authentication-time observations.

**Accepted risk**: if two API servers disagree on issuer reachability (split network), `IssuerReady` can flap. The message names the condition, and an `observedBy` hint (API server ID hash) is included in the message, never in a label.

---

## R11. Metrics (FR-036)

**Decision**: Register in the kube-apiserver legacy registry, subsystem `apiserver_authentication_workload_identity_federation`:
- `attempts_total{result=success|no_match|invalid|conflict}` (counter)
- `issuer_fetch_total{result=<classified reason>|success}` (counter)
- `issuer_fetch_duration_seconds{result}` (histogram)
- `issuer_configurations` (gauge), `federations` (gauge)
- `cache_entries` (gauge), `cache_hits_total` (counter)

No subject, issuer, namespace or federation-name labels; every label value comes from a closed set. All metrics are `ALPHA` stability.

---

## R12. Per-namespace limit enforcement (FR-012)

**Decision**: Checked in the federation storage strategy's `Validate` for create. It counts federations in the namespace via the federation informer's lister (cluster-scoped `ListWatch` shared with the authenticator). The error is `Forbidden` and names the limit and the config field (R5).

**Accepted limitation**: the informer count is eventually consistent, so N concurrent creates across N API servers can overshoot by at most N−1 for a short time. This is the same class of soft limit as ResourceQuota's cache lag. The purpose is bounding fetch loops and memory, not security. Operators who need a hard cap can additionally use ResourceQuota `count/workloadidentityfederations.authentication.k8s.io`.

**Alternatives considered**: ResourceQuota only. That needs per-namespace operator setup and doesn't give the "default 50" behaviour.

---

## R13. Group mapping semantics [resolves a spec ambiguity]

The narrative of User Story 6 says that without a grant "mapped groups receive the namespace-scoped prefix instead". Acceptance scenario 6.2 and FR-011 say a disallowed static prefix is **rejected**.

**Decision** (FR-011 wins, narrative reconciled):
- `groups.claim` with `prefix` **unset or empty**: the system prepends `wif:<federation-namespace>:` automatically. This is the "receive the namespace-scoped prefix" case.
- `groups.claim` with a non-empty `prefix`: the prefix must be `wif:<ns>:` or a granted prefix for that namespace, otherwise create/update is rejected. A prefix starting with `system:` is always rejected.
- `groups.expression`: output is not rewritten. Every produced group must start with an allowed prefix, otherwise authentication fails (`invalid`) and `ClaimMappingValid=False` (reason `GroupPrefixNotAllowed`).
- Runtime check is universal: on every authentication, *all* mapped groups are re-checked against the **current** grants. A grant revoked after creation therefore takes effect within the propagation bound, even for static prefixes.
- Grants themselves can't use a prefix starting with `system:` or `wif:`, and must be non-empty.

---

## R14. Feature gate, API enablement, and version

**Decision**:
- Feature gate `WorkloadIdentityFederation` in `pkg/features/kube_features.go`: `{Version: "1.39", Default: false, PreRelease: Alpha}`, owner SIG Auth. It needs the master branch to have bumped to 1.39 (`DefaultKubeBinaryVersion`). If implementation lands before the bump, the versioned entry still targets 1.39, consistent with the spec's schedule.
- `authentication.k8s.io/v1alpha1` gets new **etcd-backed** resources. The group version is currently registered but serves nothing (`SelfSubjectReview v1alpha1` was removed in 1.32). Re-add `v1alpha1Storage` in `pkg/registry/authentication/rest/storage_authentication.go`, disabled by default (alpha APIs need `--runtime-config=authentication.k8s.io/v1alpha1=true`). The aggregator priority entry already exists (`pkg/controlplane/apiserver/aggregator.go:325`).
- Gate-off behaviour (FR-001, edge case "Downgrade"): resources aren't installed, the authenticator isn't constructed, stored objects are ignored. When the gate is on but the API isn't enabled, the authenticator stays off and a startup warning is logged.

---

## R15. kubectl

**Decision**:
- `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go`, following the `create_serviceaccount.go`/`create_token.go` patterns: `--issuer` (`github` → `https://token.actions.githubusercontent.com`, `gitlab` → `https://gitlab.com`, else must parse as `https` URL), `--service-account` (required), `--subject` (repeatable, ≥1), `--audience` (repeatable). When `--subject` is missing the error shows an issuer-specific example (`repo:<org>/<repo>:ref:refs/heads/main` for GitHub, `project_path:<group>/<project>:ref_type:branch:ref:main` for GitLab).
- `kubectl describe`: a `WorkloadIdentityFederationDescriber` and a `WorkloadIdentityFederationGrantDescriber` in `staging/src/k8s.io/kubectl/pkg/describe/describe.go`.
- Server-side table printing in `pkg/printers/internalversion/printers.go`. Columns: `ISSUER`, `SERVICE ACCOUNT`, `ISSUER READY`, `SA FOUND`, `AGE`.
- `kubectl auth whoami` already prints `Extra`. No change; covered by a test.

Open questions 1 and 3 from the spec (`--repo`/`--branch`, `spec.paused`) are out of alpha, as the spec states.

---

## R16. Validation approach

**Decision**: Hand-written validation in `pkg/apis/authentication/validation`, because it has to compile CEL through the shared authentication compiler and look up group-prefix grants. Simple field constraints also get `+k8s:` declarative validation tags where the current declarative-validation generator supports them (`+k8s:required`, `+k8s:maxItems`, `+k8s:format=k8s-short-name`). Hand-written code stays authoritative, following the migration pattern used by other alpha APIs.

Limits: `subjects` 1–64 entries, each ≤ 512 bytes. `audiences` ≤ 16, each ≤ 256 bytes. `claimValidationRules` ≤ 16. `claimMappings.extra` ≤ 16. `certificateAuthority` ≤ 64 KiB. Grant `federations` 1–32. Server-written `recentSubjects` ≤ 20 with subjects truncated to 512 bytes. `status.conditions` ≤ 8.

---

## R17. Testing strategy

**Decision**:
- **Unit**: issuer transport (redirect to `http`, to `127.0.0.1`, to `169.254.169.254`, to RFC1918, DNS rebinding through a fake resolver, >10 hops, oversized body, slow body, HTML 200, 404, TLS untrusted). Classified messages contain no body bytes (fuzz with a sentinel string in bodies). KeySet refresh and limiter refusal. Subject pattern matching including the delimiter warning. Group-prefix enforcement including `system:masters`. Cache dependency invalidation. Time-claim skew. Conflict path. Identity shape. Benchmarks for SC-006.
- **Validation and strategy**: `pkg/apis/authentication/validation`, `pkg/registry/authentication/workloadidentityfederation*` (limit, `serviceaccounts/token` checks, status-only writes).
- **Integration** (`test/integration/apiserver/workloadidentityfederation/`): reuses the TLS issuer helpers from `test/integration/apiserver/oidc`. Covers User Stories 1, 2 (revocation timing ≤ 60 s for federation, SA and grant deletion, and subject removal), 4, 5 (two issuers), 6, 7, TokenReview, SelfSubjectReview and audit extra. Includes the negative suite for SC-004 and SC-005 and the S1 forged-token regression test.
- **etcd storage test**: `test/integration/etcd/data.go` entries for both resources.
- **RBAC golden data**: `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/cluster-roles.yaml`.
- **e2e** (`test/e2e/auth/workload_identity_federation.go`): tagged `[FeatureGate:WorkloadIdentityFederation] [Alpha]`. The cluster federates its *own* SA issuer, served by an in-cluster agnhost issuer allowed through `allowedHostSuffixes` in the job's auth config.
- **kubectl**: unit tests for `create` and describe output.
