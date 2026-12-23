# Research: Namespaced Workload Identity Federation

## Decisions

### API registration and storage

- **Decision**: Add the public `WorkloadIdentityFederation` types to `staging/src/k8s.io/api/authentication/v1alpha1`, internal types and conversion/validation under `pkg/apis/authentication`, and persistent storage through `pkg/registry/authentication/rest` using the generic registry and a status subresource.
- **Rationale**: Kubernetes staging is the source of truth for public `k8s.io/*` APIs. The authentication API group already has a REST storage provider, but it currently serves reviews rather than a persistent resource. The generic registry already supplies namespaced storage and status-subresource patterns.
- **Alternatives considered**: A CRD or a separate API group. Both would diverge from the requirement for a built-in authentication API and create unnecessary API machinery.

### Feature lifecycle

- **Decision**: Add an alpha `WorkloadIdentityFederation` feature gate, default false, and require it when serving/storage is enabled and when the authenticator is constructed. Keep normal API resource configuration checks as an independent gate.
- **Rationale**: Alpha built-in APIs in this repository are disabled by default, and a feature gate alone does not install persistent resource storage.
- **Alternatives considered**: Serving the resource whenever its group-version is enabled. That would violate the specified disabled-by-default behavior and could expose configuration without enabling the authenticator.

### Authentication path and precedence

- **Decision**: Implement a dynamic token authenticator after all operator-configured authenticators in the established bearer-token chain. It reads immutable, synchronized informer snapshots, evaluates same-issuer candidates in creation-time order, and continues to later candidates when an earlier candidate fails its configured checks.
- **Rationale**: `pkg/kubeapiserver/authenticator/config.go` constructs the bearer-token chain and currently puts operator JWT authentication after ServiceAccount authentication, followed by the configured webhook. `staging/src/k8s.io/apiserver/pkg/authentication/token/union/union.go` continues after an unsuccessful authenticator. Appending federation after the configured authenticators preserves their precedence. Synchronized snapshots avoid issuer API calls on the request path.
- **Alternatives considered**: Synchronous API reads or discovery/JWKS fetches during authentication. These add network latency and dependency to every request and conflict with the p99 target. A separate authentication service would change the deployment and trust model.

### Identity and token validation

- **Decision**: Reuse Kubernetes OIDC/JWT verification and CEL conventions where compatible; verify issuer, signature, `exp`, `nbf`, `iat` with 60 seconds of skew, audience, subject rule, and configured claim rules. Build the identity from the target ServiceAccount's standard name, UID, and groups. Add group mappings and federation provenance only through `user.Info.Extra`; do not allow mappings to set username or UID.
- **Rationale**: The spec requires the existing ServiceAccount's exact Kubernetes identity and explicitly forbids a new identity kind or independent username/UID mapping. Existing authn response extras already propagate through TokenReview, SelfSubjectReview, `kubectl auth whoami`, and audit records.
- **Alternatives considered**: A new user name format or username/UID claim mapping. These could bypass the permissions and identity continuity promised by the ServiceAccount reference.

### Readiness and revocation

- **Decision**: Reconcile issuer readiness and ServiceAccount availability asynchronously with informer/workqueue patterns. Authentication uses informer-backed federation and ServiceAccount state, requires initial sync, fails closed for stale state or missing ServiceAccounts, and invalidates decisions on observed updates/deletes. Keep request-result cache freshness/invalidation within 60 seconds. Use the configured cache TTL (default 15 minutes) for discovery/JWKS material only.
- **Rationale**: Issuer state and target availability need user-readable status, while synchronous network work cannot meet authentication latency and availability goals. Long-lived object or result caches would violate the explicit revocation deadline.
- **Alternatives considered**: A single 15-minute cache for federation, ServiceAccount, key material, and decisions. The cache duration would permit revoked trusts to remain active too long. Accepting missing ServiceAccounts during a GitOps grace period conflicts with the revocation requirement in the spec.

### Recent subject status

- **Decision**: Maintain at most 20 distinct subjects and last-seen times per federation. Record observations through bounded, asynchronous aggregation and conflict-safe status updates; keep subject values and issuer URLs out of metric labels.
- **Rationale**: Direct storage writes in the authentication request path would increase latency and write load. Bounded aggregation keeps API status and metrics controlled.
- **Alternatives considered**: Unbounded request-time status writes or a separate status API. The former does not scale; the latter is explicitly deferred by the feature assumptions.

### Namespace quota

- **Decision**: Enforce the per-namespace federation count during create (and any update that can add a record), default 50, with a kube-apiserver operator setting for the limit. Make the check concurrency-safe for simultaneous creates within one namespace.
- **Rationale**: The limit is an admission constraint, not a reconciliation outcome; concurrent creates must not exceed it.
- **Alternatives considered**: Enforcing the cap in the readiness controller. That would accept excess resources before asynchronous reconciliation.

### kubectl and observability

- **Decision**: Add the create command following staged kubectl create conventions; provide a federation-specific describer for configuration, status, and recent subjects. Use component-base metrics with bounded result labels and expose authentication outcomes, issuer-fetch outcomes/duration, and current cache entry count.
- **Rationale**: Generic describe does not render the required recent-subject/readiness view. Existing kubectl create commands and service-account external JWT metrics provide local conventions.
- **Alternatives considered**: Depending only on generic YAML output or adding issuer/subject metric labels. The first misses the specified describe experience; the latter creates unbounded/high-cardinality metrics.

## Repository Findings

- `pkg/registry/authentication/rest/storage_authentication.go` installs the authentication API resources; `authentication.k8s.io/v1alpha1` is registered and has version priority but no persistent resource storage yet.
- `pkg/apis/authentication/install/install.go` and the authentication type/version packages are the internal scheme integration points. Generated conversions, deep-copy, defaults, validations, protobuf/OpenAPI outputs must use repository generators (`make update`); generated files are not hand-edited.
- `pkg/kubeapiserver/authenticator/config.go` constructs token authenticators. TokenReview uses the complete request authenticator in `pkg/registry/authentication/tokenreview/storage.go`; SelfSubjectReview and audit already copy user extras.
- `staging/src/k8s.io/kubectl/pkg/cmd/create/create.go` registers create subcommands. `staging/src/k8s.io/kubectl/pkg/describe/describe.go` delegates resource rendering to explicit describers. `kubectl auth whoami` already prints `SelfSubjectReview` extras.
- `pkg/features/kube_features.go` owns Kubernetes feature gates. `pkg/controller/storageversionmigrator` demonstrates informer/workqueue status reconciliation. `pkg/serviceaccount/externaljwt/metrics` demonstrates component-base metrics registration.
- `test/utils/oidc/testserver.go` supplies a reusable TLS OIDC server for tests.
