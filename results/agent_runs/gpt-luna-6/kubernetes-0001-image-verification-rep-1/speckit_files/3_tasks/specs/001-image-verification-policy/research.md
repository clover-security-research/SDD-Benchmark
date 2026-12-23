# Research: Image Signature & Attestation Verification Policy

## Decisions

### API and control-plane integration

**Decision**: Add `imageverification.k8s.io/v1alpha1` as a built-in API group with cluster-scoped `ImageVerificationPolicy` and namespace-scoped `ImageVerificationPolicyBinding`. Register its API types, storage, discovery, clients, and informers through Kubernetes' normal in-tree API machinery. Add a new validating admission plugin rather than extending `ImagePolicyWebhook`.

**Rationale**: The feature requires API-server-native admission decisions and an alpha feature gate. Kubernetes public built-in API types are maintained in `staging/src/k8s.io/api`; this checkout's `imagepolicy.k8s.io/v1alpha1` is an ImageReview webhook protocol, not persistent policy storage. Existing in-tree API groups have internal representations and registration under `pkg/apis`, REST storage under `pkg/registry`, and control-plane scheme registration. The legacy `plugin/pkg/admission/imagepolicy` is useful for Pod and subresource handling, but delegates decisions to a webhook and has legacy Pod-mutation behavior on fail-open.

**Alternatives considered**: CRDs plus an independently deployed webhook/controller are simpler to install, but do not themselves add in-process Pod admission or the requested kube-apiserver feature-gate integration. Reusing ImageReview would conflate a webhook request/response protocol with persisted policy resources.

**Repository evidence**: `staging/src/k8s.io/api/imagepolicy/v1alpha1/types.go`; `pkg/apis/imagepolicy`; `pkg/controlplane/import_known_versions.go`; `pkg/registry/admissionregistration`; `plugin/pkg/admission/imagepolicy/admission.go`; `pkg/kubeapiserver/options/plugins.go`.

**External reference**: Kubernetes documents CRDs as the API extension path for adding custom resource types, while this feature requires additional Pod admission behavior ([Custom resources](https://kubernetes.io/docs/concepts/extend-kubernetes/api-extension/custom-resources/)).

### Admission scope, feedback, and feature gate

**Decision**: Implement a focused validating plugin that handles Pod create/update plus `ephemeralcontainers` and `dynamic` subresources. Extract regular, init, and ephemeral container images; evaluate every active matching binding and policy; never mutate the submitted Pod. Use informer-backed listers for policies, bindings, namespace skip annotations, and parameter objects. Emit policy mismatch warnings through `k8s.io/apiserver/pkg/warning` and request audit annotations through `k8s.io/apiserver/pkg/audit`. Register an alpha gate with default `false`, and gate API exposure and plugin behavior consistently.

**Rationale**: `plugin/pkg/admission/imagepolicy/admission.go` already demonstrates Pod filtering and the two image-changing subresources. `plugin/pkg/admission/security/podsecurity/admission.go` demonstrates warning delivery. `pkg/features/kube_features.go` and `pkg/kubeapiserver/options/plugins.go` own gate and plugin registration patterns. Kubernetes admission webhooks are latency-sensitive, which supports informer lookups, a bounded deadline, and avoiding per-image control-plane reads ([admission webhook good practices](https://kubernetes.io/docs/concepts/cluster-administration/admission-webhooks-good-practices/)).

**Alternatives considered**: A mutating plugin is unnecessary and conflicts with the no-mutation requirement. Dynamic admission webhooks require a separately deployed network service and introduce another failure domain. Reusing the legacy plugin would retain its webhook protocol and fail-open mutation behavior.

**Configuration error behavior**: A binding with a missing policy, or a parameter reference that cannot be resolved, is invalid control-plane configuration and rejects selected Pod admission with an actionable error. `Fail`/`Ignore` govern unavailable registry/trust verification for a loaded active policy; they do not turn malformed policy configuration into a silent bypass.

### Signature, attestation, and digest verification

**Decision**: Use Cosign's Go verification APIs behind a narrow internal verifier interface. Resolve a tag once per admission decision to a registry digest, then fetch and verify signature and attestation artifacts against that digest. Use the already-pinned Kubernetes CEL implementation for policy expressions, compile expressions when policy or parameter resource versions change, and apply CEL cost limits. Do not shell out to the Cosign CLI.

**Rationale**: Cosign provides OCI artifact discovery plus signature and attestation verification; the lower-level `sigstore-go` library intentionally omits container image discovery and verification ([Cosign verification implementation](https://github.com/sigstore/cosign/blob/main/pkg/cosign/verify.go), [sigstore-go scope](https://github.com/sigstore/sigstore-go/blob/main/README.md)). Cosign's documented tag-based discovery resolves tags to digests before locating signature artifacts ([Cosign signature specification](https://github.com/sigstore/cosign/blob/main/specs/SIGNATURE_SPEC.md)). Kubernetes already pins `cel.dev/cel-go` and exposes CEL environments with program cost controls under `staging/src/k8s.io/apiserver/pkg/cel/environment`.

**Alternatives considered**: `sigstore-go` alone does not fetch/discover container artifacts. A CLI subprocess is harder to bound, configure, and operate inside kube-apiserver. A custom OCI/Sigstore implementation would duplicate substantial verification logic.

**Identity set constraint**: The current Cosign verification option construction rejects more than one `CheckOpts.Identity` even though a separate certificate policy helper can iterate identities ([current Cosign source](https://github.com/sigstore/cosign/blob/main/pkg/cosign/verify.go)). The adapter must implement the policy's authorized identity set as explicit OR alternatives, each independently checked by the cryptographic verifier, or use a compatible upstream API that natively accepts the set. It must not accept an identity match without the corresponding verified signature. Add coverage for multiple allowed and disallowed identities.

### Registry access, trust services, and timeout classification

**Decision**: Use an OCI registry client with context-aware requests and Cosign's trust configuration for public Sigstore defaults or explicitly configured private trust roots/services. Propagate one timeout context through digest resolution, OCI retrieval, transparency/trust requests, and attestation verification. When more than one policy applies, the request deadline is the shortest configured timeout among those policies, keeping the combined admission operation bounded. Resolve credentials only from the admitted Pod's namespace-scoped image pull credentials (or explicit cluster configuration), and constrain each credential to the registry host in that image reference. Do not read or send unrelated namespace secrets.

**Rationale**: The root `go.mod` has no direct Cosign or registry transport dependency; any addition must follow `hack/pin-dependency.sh` and `hack/update-vendor.sh`, not `go mod tidy`. The [go-containerregistry project](https://github.com/google/go-containerregistry) is a candidate OCI transport if Cosign does not provide the needed context and credential behavior. Per-request cancellation is required to keep remote services within the admission latency budget. Verification unavailability (timeout, registry, trust service, or unavailable material) is represented separately from a completed invalid signature or failed predicate so FR-012 and FR-013 remain independent.

**Alternatives considered**: An unbounded/default HTTP client can exceed apiserver request latency. Requiring all registries to be anonymous would violate the spec's private-registry assumption. Broadly loading namespace Secrets or reusing credentials across registry hosts would unnecessarily widen credential exposure.

### Cache and observability

**Decision**: Keep a bounded, concurrency-safe in-memory decision cache in each kube-apiserver process with configurable TTL defaulting to five minutes. Key entries by resolved digest, policy UID/resourceVersion, and the UID/resourceVersion of every effective parameter object. Keep compiled CEL programs keyed by policy and parameter versions. Export bounded-cardinality counters for decisions, fail-open outcomes, and cache hits/misses, plus a verification-duration histogram. Record compact JSON audit data under `image-verification.k8s.io/decision`; return concise actionable warnings for Warn mismatches.

**Rationale**: Digest identity prevents tag movement from reusing an old result. Including every policy and parameter version prevents namespace trust inputs from leaking decisions across bindings. A per-process cache is shared across requests handled by one API-server instance; each HA API server keeps its own cache and may independently verify a miss. Kubernetes audit annotations are attached to the admission audit context, not written into the submitted Pod.

**Alternatives considered**: A distributed cache adds an external service and failure mode. Caching by tag, policy name alone, or only cluster-wide parameter versions can reuse stale or cross-namespace decisions. Persisting each decision as an API resource is unnecessary and would add write contention to admission.

## Repository conventions and validation

- Go source uses the repository's standard license boilerplate; generated `zz_generated.*` and protobuf files are produced by `make update` and are not hand-edited.
- Built-in public API types belong under `staging/src/k8s.io/api`; internal types, validation, conversion, install, storage, and discovery follow their existing `pkg/apis`, `pkg/registry`, and control-plane patterns.
- A feature gate requires an owner and KEP reference in the normal Kubernetes feature proposal process. This plan assumes that process supplies them before implementation.
- Verification tests use a fake OCI/trust transport for deterministic cases, then apiserver integration tests exercise real API admission plumbing. Live public registry or Sigstore dependencies are not required for routine tests.
- Primary references: [Kubernetes CEL](https://kubernetes.io/docs/reference/using-api/cel/), [Kubernetes admission webhook behavior and timeout](https://kubernetes.io/docs/reference/access-authn-authz/extensible-admission-controllers/), [Cosign Go API](https://pkg.go.dev/github.com/sigstore/cosign/v3/pkg/cosign).
