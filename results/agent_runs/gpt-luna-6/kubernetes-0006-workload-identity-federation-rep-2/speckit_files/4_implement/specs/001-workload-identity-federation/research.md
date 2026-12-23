# Research: Namespaced Workload Identity Federation

This research resolves the implementation choices left open in the specification and records the existing Kubernetes integration points inspected for planning. No blocking clarification remains.

## API and resource storage

**Decision**: Add `WorkloadIdentityFederation` to the existing `authentication.k8s.io/v1alpha1` API and install it through the built-in authentication API group. Use a namespaced generic registry resource with a status subresource. Gate discovery, storage, admission, and authentication on `WorkloadIdentityFederation`.

**Rationale**: The repository already defines `authentication.k8s.io/v1alpha1` in `staging/src/k8s.io/api/authentication/v1alpha1`; internal authentication API registration is in `pkg/apis/authentication`, and API group REST storage is registered from `pkg/registry/authentication/rest/storage_authentication.go`. The existing group is a built-in API, so this resource does not need a CRD or a new API group. API types and generated artifacts belong in staging and must follow `make update`.

**Alternatives considered**: A CRD would let a separately installed controller own the resource, but would make authentication configuration dependent on an external controller and would not integrate as a built-in authentication API. A new API group is unnecessary and would fragment authentication APIs.

## Dynamic JWT verification and claim behavior

**Decision**: Build a federation-specific dynamic token authenticator in `pkg/kubeapiserver/authenticator/workloadidentityfederation`. Reuse `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc` for discovery, signing keys, JWT signature and issuer/audience validation, and reuse its CEL claim validation/mapping components. Add a wrapper that requires `iat` and `jti`, applies the specified 60-second time skew, tries each matching federation in deterministic creation order, and emits ServiceAccount username/UID/groups regardless of token username/UID claims.

**Rationale**: `pkg/kubeapiserver/authenticator/config.go` already builds the operator-configured JWT authenticators, while the OIDC package performs key refresh and supports custom discovery URLs and CAs. The same CEL machinery avoids changing operator claim-expression semantics. Native ServiceAccount token validation in `pkg/serviceaccount` is specific to Kubernetes-issued private claims and is not an external OIDC validator.

**Alternatives considered**: Reusing the complete operator JWT authenticator without an identity wrapper would allow token claims to determine username/UID, contrary to FR-006 and FR-010. Implementing discovery, JWKS refresh, signature validation, and CEL from scratch would duplicate existing security-sensitive code.

## Authenticator precedence and TokenReview

**Decision**: Append federation authentication after every existing configured authenticator, including operator JWT and webhook authenticators. Keep the result as a normal `user.Info` response with federation and credential ID values in `Extra`.

**Rationale**: The request authenticator chain is assembled in `pkg/kubeapiserver/authenticator/config.go`. TokenReview storage in `pkg/registry/authentication/tokenreview/storage.go` invokes that same authenticator and copies identity fields into its response. `kubectl auth whoami` already renders `UserInfo.Extra`; `SelfSubjectReview` and audit identity plumbing likewise consume the standard user object.

**Alternatives considered**: A separate federation TokenReview path or a new identity endpoint would duplicate existing authentication behavior and would not automatically affect ordinary API requests, audit events, or SelfSubjectReview.

## Cross-namespace authorization

**Decision**: Require explicit consent on the target ServiceAccount using the annotation `authentication.k8s.io/workload-identity-federation-allow`. Its comma-separated entries are exact federation references in `<namespace>/<name>` form. Same-namespace references need no annotation. Admission checks existing cross-namespace targets on create/update; the authenticator checks the annotation again at use time. Missing ServiceAccounts remain non-ready and cannot authenticate until they exist and, for a remote target, consent is present.

**Rationale**: Consent is controlled by a principal able to update the target ServiceAccount in the target namespace and is scoped to one federation and one ServiceAccount. Checking on every request makes consent revocable without waiting for the successful-decision cache to expire. A status condition reports whether cross-namespace consent is currently present.

**Alternatives considered**: A namespace-wide allow-list grants access to every ServiceAccount in the namespace and is broader than the product team's stated consent. A separate grant API is more explicit but adds another resource, storage type, RBAC rules, and lifecycle to an alpha feature. Accepting a cross-namespace reference based only on the federation creator's permissions would not express target-namespace consent.

## Cache and revocation model

**Decision**: Keep issuer discovery and JWKS refresh asynchronous and cached by issuer configuration. Cache successful token verification/mapping for a configurable duration (default 15 minutes), capped by token expiry. On every request, check the current federation generation and ServiceAccount existence/UID and cross-namespace annotation against informer state. Watch updates/deletions invalidate entries. Fail closed if informer state has not advanced or been confirmed within 60 seconds. Do not put WIF responses behind the existing whole-token cache in a way that skips these live checks.

**Rationale**: `staging/src/k8s.io/apiserver/pkg/authentication/token/cache` provides a generic response cache, but a cached full identity would otherwise hide federation or ServiceAccount deletion. Separating cryptographic verification reuse from dynamic authorization inputs permits a useful cache while retaining the revocation limit. An unready issuer or stale informer state must never make an unverified token acceptable.

**Alternatives considered**: Relying only on a 15-minute token response cache violates the 60-second revocation requirement. Disabling all caching makes issuer verification needlessly expensive and places the 2 ms p99 goal at risk.

## Namespace federation limit

**Decision**: Add an operator-configurable maximum with default 50 and enforce it through a quota-style admission reservation using an atomic namespace-scoped compare-and-swap counter. Release reservations on deletion and reconcile reservations from stored federation objects after restart. Do not rely on a list-then-create check alone.

**Rationale**: Multiple kube-apiserver replicas can concurrently create objects in one namespace. A local mutex or preflight list can race and exceed the configured limit. The reservation makes the decision cluster-wide; reconciliation repairs interrupted create/delete flows.

**Alternatives considered**: A per-process counter is incorrect in an HA control plane. A plain collection count in admission has a check/use race. Requiring users to create a `ResourceQuota` would not enforce a default limit of 50 for every namespace.

## Issuer retrieval and diagnostics

**Decision**: Use the API server's configured egress selector for discovery and JWKS requests. Require HTTPS URLs, apply request timeouts and response size limits, support the configured CA, and retain the fetched URL plus HTTP status and at most 1 KiB of response body or the connection/TLS error in issuer readiness diagnostics. Share provider/key refresh work for identical issuer, discovery URL, and CA configurations.

**Rationale**: The specification explicitly supports internal issuers and diagnostic details. API-server egress controls preserve cluster operator routing policy while supporting internal network paths. Bounded responses and timeouts limit the cost of a namespace administrator configuring an unavailable endpoint.

**Alternatives considered**: Performing discovery synchronously on each authentication request would add network latency and make issuer outages block request authentication. Reporting only a generic not-ready condition would not meet FR-012.

## Status and recent subjects

**Decision**: Report `IssuerReady`, `ServiceAccountFound`, and a cross-namespace authorization condition. Store issuer diagnostics in the condition message and keep at most 20 subjects ordered by last-seen time, deduplicated by subject. Record successful observations in a bounded in-memory queue and flush coalesced status updates asynchronously with optimistic retry/merge.

**Rationale**: Authentication is latency-sensitive and must not synchronously write status for every token. Coalescing avoids turning per-request authentication into high-volume etcd writes. A status subresource keeps authentication configuration separate from server-owned status.

**Alternatives considered**: Writing status on each successful request creates unnecessary write amplification. An unbounded subject history violates the information bound and allows unbounded status growth.

## Metrics

**Decision**: Add component-base metrics for federated authentication outcomes, issuer fetch outcomes/durations, and current cached federation identity count. Use bounded labels such as result/reason; do not use token subject, JTI, federation name, or arbitrary issuer URL as metric labels.

**Rationale**: Kubernetes API-server metrics use component-base registration and low-cardinality label patterns. Arbitrary workload claims and per-federation URLs can have large cardinality and may contain sensitive identifiers.

**Alternatives considered**: High-cardinality per-subject or per-JTI counters would be expensive and expose identity information. Logs alone do not provide aggregate outcomes, duration, or cache-size monitoring required by FR-019.

## kubectl integration

**Decision**: Add a dedicated create command and describer in the existing staging kubectl packages. Populate `UserInfo.Extra` for `kubectl auth whoami`; no separate whoami command implementation is needed.

**Rationale**: Create command registration is in `staging/src/k8s.io/kubectl/pkg/cmd/create/create.go`; per-resource describe behavior is in `staging/src/k8s.io/kubectl/pkg/describe/describe.go`. `kubectl auth whoami` already displays extra identity fields.

**Alternatives considered**: Generic resource output does not provide the required issuer diagnostics and recent-subject summary. Duplicating `whoami` output logic is unnecessary when the authenticator returns standard identity data.

## No-clarification audit

All plan template fields are resolved from the specification and repository inspection: Go/Kubernetes API machinery are fixed by the checkout; storage is the built-in API registry; test tooling is the repository's Go test targets; status history and cross-namespace consent decisions are recorded above. No `NEEDS CLARIFICATION` items remain.

