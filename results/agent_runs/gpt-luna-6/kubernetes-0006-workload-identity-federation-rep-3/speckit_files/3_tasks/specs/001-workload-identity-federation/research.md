# Research: Namespaced Workload Identity Federation

## Dynamic OIDC token verification

**Decision**: Add a dynamic token authenticator to the existing kube-apiserver bearer-token chain. Reuse and, if necessary, narrowly extend `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc` so issuer discovery, TLS roots, JWKS refresh, signature verification, and standard time checks are shared per issuer. Evaluate each federation's audience, subject, claim-validation rules, and group/extra mappings against the verified claims and the current federation snapshot. Append this authenticator after operator-configured token authenticators, including the token webhook, so any configured authenticator's successful identity wins. Keep failed candidates non-fatal so another federation with the same issuer can still match.

**Rationale**: `pkg/kubeapiserver/authenticator/config.go` assembles the standard token chain; TokenReview uses the same request authenticator. `staging/src/k8s.io/apiserver/pkg/authentication/token/union` tries later authenticators after a failed candidate. The existing OIDC implementation already provides discovery, signing-key verification, audience/time checks, CEL claim rules, and health checks. Its static JWT config requires unique issuer URLs and fixed mappings, so instantiating one static authenticator for every federation would fail the duplicate-issuer and dynamic ServiceAccount mapping requirements.

**Alternatives considered**: Create one static JWT authenticator per federation (rejected because duplicate issuer URLs and dynamic target identities are unsupported); implement JWT/JWKS verification from scratch (rejected because it duplicates security-sensitive protocol code); authenticate through a new API endpoint (rejected because ordinary bearer auth and TokenReview must share the behavior).

## Authentication precedence, caching, and revocation

**Decision**: Run WIF after all operator-configured token authenticators. Cache issuer discovery and key material by issuer configuration, but do not cache accepted WIF identities beyond 30 seconds unless cache entries are invalidated on federation, grant, and ServiceAccount changes. Resolve the target ServiceAccount's current UID from watched state before returning an identity. Bound informer/cache staleness so deleted, disabled, changed, or revoked configuration cannot continue to authenticate beyond 60 seconds; fail closed on stale state.

**Rationale**: The spec requires configured-authenticator precedence and 60-second revocation, including ServiceAccount delete/recreate. The existing token result cache (`staging/src/k8s.io/apiserver/pkg/authentication/token/cache`) uses fixed TTLs and does not inherently track WIF object generations. A live UID check prevents reuse of a deleted account's former identity.

**Alternatives considered**: Reuse the existing success cache without invalidation (rejected because its TTL may exceed revocation bounds); rely only on a periodically refreshed global cache (rejected unless its maximum staleness is explicitly below 60 seconds); accept the configured ServiceAccount name without UID lookup (rejected because a recreated account must have a different UID).

## Cross-namespace consent

**Decision**: Add a namespaced `WorkloadIdentityFederationGrant` in `authentication.k8s.io/v1alpha1`. The grant is created in the target namespace and names one source federation (`namespace` and `name`) and one local ServiceAccount. A cross-namespace reference is usable only while that exact grant exists and the target ServiceAccount exists. Source federation authors cannot create or modify grants in another namespace. Revoke via deleting the grant; propagate informer changes within the 60-second revocation budget.

**Rationale**: Consent must be controlled by the target namespace and revoked independently of the source federation. A target-owned API object makes ownership, RBAC, audit, and revocation explicit.

**Alternatives considered**: A ServiceAccount annotation (smaller API, but makes consent management an annotation convention and couples grant lifecycle to ServiceAccount writes); an unrestricted namespace/name reference (rejected because a federation author could select another namespace's identity without consent); a cluster-scoped grant (rejected because it gives target teams less direct ownership).

## Native API and storage integration

**Decision**: Introduce the alpha resources under the staged public API package `staging/src/k8s.io/api/authentication/v1alpha1`, internal API registration under `pkg/apis/authentication`, and generic REST storage under `pkg/registry/authentication`. Register the resources through the authentication REST storage provider and control-plane API registration. Use generic etcd storage with separate status subresources and strategies that protect spec and metadata on status updates. Add the `WorkloadIdentityFederation` alpha feature gate with a false default and gate both API exposure and authentication.

**Rationale**: The repository's native API path follows staged public APIs, internal package registration, generic registry storage, and control-plane group registration. `pkg/registry/networking/servicecidr` is a local reference for generic storage and isolated status update strategies. `pkg/features/kube_features.go` contains the versioned gate registry.

**Alternatives considered**: A CRD or aggregated API server (rejected because Kubernetes built-in authn and feature-gate plumbing are required); modifying `generated.*` files directly (rejected by repository rules; generators must be run with `make update`).

## Claim validation and identity mapping

**Decision**: Reuse Kubernetes authentication CEL compilation and evaluation for claim validation and expressions. Validate expressions at create/update time. Support exact subject strings and prefixes with a single trailing `*`; an empty subject list accepts any subject from the issuer. Require the target ServiceAccount to be present. Construct username and UID only from that live ServiceAccount; append the standard ServiceAccount groups, then configured groups/extras, and finally set reserved federation and optional `jti` credential extras so user mappings cannot override them.

**Rationale**: This matches the feature's constrained identity model and Kubernetes OIDC claim mapping conventions while ensuring federation authors cannot select an arbitrary username or UID.

**Alternatives considered**: Treat all claim strings as exact subject values (rejected because the spec includes prefix matching); expose CEL for username/UID (rejected because it violates the fixed-identity security requirement); accept expressions that compile only at authentication time (rejected because invalid configurations must be rejected before use).

## Issuer fetch security and diagnostics

**Decision**: Restrict issuer and discovery URLs to HTTPS, enforce a bounded timeout and response body size, reject redirects, apply the configured CA bundle, and use API-server egress selection. Because namespace users can configure fetch targets, the transport must reject loopback, link-local, and control-plane service destinations after DNS resolution at dial time. Private routable issuer addresses are allowed only through an operator-configured egress policy, so internal build-cluster issuers remain usable without granting unrestricted access to control-plane networks. Record attempted URL, HTTP status when available, and at most 1 KiB of sanitized response text in status; never record request credentials or unbounded response bodies.

**Rationale**: Dynamic issuer configuration would otherwise let a namespaced API author induce API-server requests to arbitrary internal endpoints. Fetching only during asynchronous discovery/key refresh avoids putting slow issuer I/O on every request. Bounded status diagnostics meet the feature requirement without storing arbitrary response bodies.

**Alternatives considered**: Follow redirects and trust the initial hostname (rejected because redirects can bypass destination checks); allow arbitrary HTTP or unrestricted destinations (rejected because it weakens issuer authenticity and can expose control-plane network access); ban every private IP (rejected because it prevents clusters from trusting reachable private build-cluster issuers); perform discovery synchronously on every token request (rejected because it harms latency and availability).

## Namespace federation limit

**Decision**: Expose an API-server operator setting for the maximum federations per namespace, default 50, and enforce it through quota admission accounting for the federation count resource. The server-side hard cap cannot be raised by a namespace's ResourceQuota. Use the quota reservation/update mechanism to serialize concurrent writes across API servers; do not implement the cap as a cached LIST/count admission check. Cover creates, updates, and deletes with retry/conflict tests.

**Rationale**: The spec explicitly requires the maximum to hold under concurrent creates. Informer counts are eventually consistent and can let concurrent requests through. The API server's ResourceQuota admission path is the existing Kubernetes mechanism for object-count admission and usage accounting.

**Alternatives considered**: Informer LIST/count (rejected because it races across servers); a per-process mutex (rejected because it does not coordinate API-server replicas); a namespace-owned quota alone (rejected because namespace admins could raise it above the operator cap).

## Recent-subject status and metrics

**Decision**: Maintain a bounded, deduplicated 20-subject recent-use window in memory and persist merged snapshots asynchronously through the status subresource with a rate limit and conflict retries. Keep the successful authentication hot path free of per-request API writes. Export bounded-cardinality counters/histograms for auth result, issuer fetch result/duration, and cache entries; never label metrics with token, subject, issuer, or namespace.

**Rationale**: Writing status for every authentication would add etcd load and request latency. Existing API-server metrics use component-base metric registration and bounded labels. `kubectl describe` can show the status via generic resource description, and audit events already include `UserInfo.Extra`.

**Alternatives considered**: Write status on every successful request (rejected due write amplification); retain no recent subjects (rejected because status diagnostics are an alpha requirement); use subject/issuer labels in metrics (rejected due sensitive data and unbounded cardinality).

## kubectl and identity inspection

**Decision**: Add `kubectl create workloadidentityfederation` in the existing create command package, using the typed/dynamic client pipeline and standard dry-run, namespace, validation, and printer behavior. Support issuer, target ServiceAccount, subject, and audience flags, plus `github` and `gitlab` aliases. Create the cross-namespace grant from a manifest. Use generic `kubectl describe wif`; `kubectl auth whoami` already prints `UserInfo.Extra`, and audit records already retain identity extras, so no new identity-inspection protocol is needed.

**Rationale**: `staging/src/k8s.io/kubectl/pkg/cmd/create` contains native resource generators; API discovery provides short names to generic describe. `staging/src/k8s.io/kubectl/pkg/cmd/auth/whoami.go` displays the SelfSubjectReview identity, while apiserver audit request construction copies identity extras.

**Alternatives considered**: A separate client-side status command (rejected because normal describe suffices); custom `whoami` formatting (rejected because the extra map is already displayed); `--repo`/`--branch` shortcuts (deferred by the spec in favor of explicit subject values).

## Validation approach

**Decision**: Implement focused unit coverage for resource validation/defaulting, grant matching, CEL rules/mappings, OIDC verification, cache invalidation, status aggregation, and CLI alias generation. Add API-server integration coverage for ordinary request authentication, operator-authenticator precedence, TokenReview, cross-namespace consent, concurrent namespace limits, recent-subject status, audit extras, feature-off behavior, and all 60-second revocation paths. Measure the specified 1,000 requests/second and p99 latency target in a benchmark or integration load test.

**Rationale**: The high-risk requirements span API machinery, authentication, caches, and etcd concurrency, so tests must cover both local logic and cross-component behavior.

**Alternatives considered**: Unit tests alone (rejected because they cannot prove API-server wiring, audit behavior, or cross-replica concurrency); full repository verification for every iteration (not required for feature design; implementation should use focused package and integration targets first).
