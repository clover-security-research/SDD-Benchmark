# Research: Image Signature and Attestation Verification Policy

## Decisions

### Native API group and resource scopes

**Decision**: Add an alpha `imageverification.k8s.io/v1alpha1` API group with cluster-scoped `ImageVerificationPolicy` and namespaced `ImageVerificationPolicyBinding` and `ImageVerificationTrustParameters` resources. Keep cluster-controlled requirements in the policy; namespace trust parameters are accepted only when the policy explicitly delegates those trust inputs. Use normal apiserver REST storage and etcd persistence.

**Rationale**: The requested policy and binding are persisted Kubernetes resources, and this repository is the Kubernetes apiserver source tree. Existing built-in APIs separate external types under `staging/src/k8s.io/api`, internal types and validation under `pkg/apis`, and storage under `pkg/registry`. `admissionregistration` policy and binding REST storage provide patterns for a referenced cluster-scoped policy, namespace authorization, storage strategies, and API resource enablement. A dedicated group keeps image supply-chain policy independent of the legacy external `ImagePolicyWebhook` protocol.

**Alternatives considered**: A CRD-based implementation would require an external controller or webhook to provide verification and would not deliver the requested first-party apiserver behavior. Extending the existing image policy API would conflate a legacy webhook request/response API with declarative policies and bindings. A single trust-parameter resource cannot be both namespaced and cluster-scoped in Kubernetes, so cluster-controlled trust remains part of the cluster policy while delegated parameters use a namespaced resource.

### Admission integration

**Decision**: Add a separate validating admission plugin, registered and ordered through `pkg/kubeapiserver/options/plugins.go`, with client/lister injection through apiserver admission initializers. Gate API resources and evaluation behind a disabled-by-default alpha feature gate. The plugin evaluates Pods only and does not mutate them.

**Rationale**: `plugin/pkg/admission/imagepolicy/admission.go` already demonstrates Pod/subresource filtering, image iteration, caching, failure handling, and audit annotation integration. Namespace and policy resources should be consumed using informer/lister patterns already used by built-in plugins. Warning mode uses `staging/src/k8s.io/apiserver/pkg/warning`; decisions use admission audit annotations and aggregate metrics. The namespace skip label and selectors can be read from the namespace informer. Ephemeral-container updates need explicit subresource coverage.

**Alternatives considered**: Reusing `ImagePolicyWebhook` would still delegate to an external service and cannot meet the no-separate-webhook requirement. Using a mutating plugin would violate the non-mutation requirement. Storing a full per-image record in a new persisted decision resource is outside the stated entities and introduces write latency and lifecycle questions; use bounded admission audit summaries and metrics instead.

### Image resolution and credential handling

**Decision**: Resolve each in-scope image reference from the apiserver to a canonical registry digest before verification. Use a dedicated registry client/resolver interface, with credential selection ordered as Pod `imagePullSecrets`, ServiceAccount pull secrets, then configured cluster credentials. Keep registry resolution and signature/attestation verification separate.

**Rationale**: `pkg/util/parsers.ParseImageName` parses image reference syntax but does not resolve tags. The kubelet has an existing credential flow in `pkg/kubelet/images/image_manager.go`, `pkg/credentialprovider/secrets/secrets.go`, and `pkg/credentialprovider/keyring.go`, but that code executes on nodes and cannot resolve a tag during apiserver admission. Pod admission therefore needs apiserver-side resolution and carefully scoped reads of referenced Secrets/ServiceAccounts. Digest-based lookup aligns signatures and attestations with immutable content identity.

**Alternatives considered**: Reading runtime image IDs is unavailable before scheduling/pulling and cannot enforce Pod admission. Calling the kubelet image service would add a node dependency, still be too late for admission, and break the no-node-component scope. Reusing kubelet credential-provider plugins is not valid because those plugins are node-side. Credential data must not enter audit annotations, warnings, or logs.

### Signature and attestation verification

**Decision**: Use a maintained Sigstore Go verification implementation for cryptographic signature, keyless certificate identity/trust-root, and attestation bundle validation. Add a bounded OCI artifact discovery adapter for registry access. Do not implement cryptographic formats or certificate/transparency verification locally. Pin dependencies through Kubernetes' dependency scripts and verify Go compatibility, dependency size, and maintenance status during implementation.

**Rationale**: This checkout has no Sigstore, Cosign, ORAS, or go-containerregistry modules in `go.mod` or `vendor/modules.txt`. A repository-local crypto implementation would create a security-sensitive custom protocol. Sigstore's Cosign verification source composes OCI signature retrieval with Sigstore bundle, root, and verification libraries ([Cosign verification implementation](https://github.com/sigstore/cosign/blob/main/pkg/cosign/verify.go)). Sigstore's `sigstore-go` OCI example explicitly says it is not intended as production reuse ([OCI image verification example](https://github.com/sigstore/sigstore-go/blob/main/docs/oci-image-verification.md)), so the implementation must choose a production-supported verifier surface and must not treat that example as a ready-made apiserver client. The repository's existing `cel.dev/cel-go` dependency can evaluate bounded, prevalidated attestation predicate expressions without introducing a second policy language.

**Alternatives considered**: Hand-rolled verification was rejected for security and interoperability reasons. Calling the Cosign CLI as a subprocess is unsuitable for an apiserver library path, complicates cancellation and lifecycle, and adds binary distribution concerns. Using only `sigstore-go` without an OCI adapter is incomplete because OCI retrieval/discovery is a separate concern; its example is not production-ready. If dependency review rejects an appropriate maintained implementation, stop and revise feature scope rather than silently substituting custom cryptography.

### Attestation predicate rules

**Decision**: Model each required attestation with a predicate type and a CEL expression evaluated against parsed predicate JSON. Compile and validate expressions when policies are admitted or loaded; apply CEL cost limits and bounded payload sizes at evaluation time.

**Rationale**: The spec requires rules over parsed predicate data but does not define a rule language. CEL is already a Kubernetes dependency and is used by Kubernetes policy APIs. It provides structured expression validation and evaluation without introducing executable scripts.

**Alternatives considered**: A new bespoke predicate DSL adds parsing and long-term API surface. Arbitrary scripts are not acceptable in apiserver admission. Fixed field equality alone would not express a useful range of attestation rules.

### Cache, audit, metrics, and failure behavior

**Decision**: Cache deterministic verification outcomes by canonical digest and the resource revisions that affect evaluation: policy, binding, and referenced trust parameters. Apply the configured TTL (five minutes by default); do not cache transient transport/verifier outages as a passing decision. Enforce failure behavior independently for each applicable policy. Use audit annotations for a compact bounded result summary, standard response warnings in warning mode, and aggregate metrics for decisions, fail-open outcomes, cache hits, and duration.

**Rationale**: The policy revision alone is insufficient to invalidate namespace trust-parameter rotation. Admission audit annotations are already supported by `admission.Attributes.AddAnnotation`, and standard warning headers are provided by apiserver context helpers. Metrics must avoid labels with image or policy cardinality. A bounded result summary fits the request audit path; the specification does not require a durable per-decision API resource.

**Alternatives considered**: Caching by image text or tag can reuse a result after the tag points to another digest. Caching fail-open transport errors as successful results can mask recovery or changed registry state for the full TTL. High-cardinality metric labels or complete predicate payloads in audit values create avoidable resource and privacy costs.

Mutable tag references are resolved at every admission so tag movement is observed. The decision cache is keyed after resolution; therefore a digest-pinned repeated request can avoid registry and trust lookups on a cache hit, while a repeated tag reference still needs tag resolution before it can reuse a digest decision.

### Outbound request safety and admission latency

**Decision**: Apply the request context deadline (10 seconds by default) to registry and trust-service operations; bound concurrent outbound work and payload sizes; validate configured registry/trust endpoints; reject unsafe redirects and prevent credential forwarding across hosts. Record service failures without including credential values.

**Rationale**: Admission occurs on a latency-sensitive control-plane path, and the apiserver will handle credentials while making network requests. Endpoint validation and redirect rules reduce SSRF and credential disclosure risks. The spec defines a default timeout but no throughput objective.

**Alternatives considered**: Unbounded network operations can stall apiserver admission. Logging raw transport errors can expose URLs or auth context. Automatically forwarding credentials after redirects could disclose secrets to an unrelated host.

## Repository Findings

- `plugin/pkg/admission/imagepolicy/admission.go`: legacy external image policy plugin; useful for Pod/subresource handling and audit annotations, but it mutates Pod annotations on fail-open for historical reasons, so the new plugin must not copy that behavior.
- `pkg/kubeapiserver/options/plugins.go`: built-in plugin imports, registration, and execution order.
- `pkg/kubeapiserver/admission/initializer.go` and built-in plugin `SetExternalKubeInformerFactory` methods: dependency and informer readiness injection patterns.
- `staging/src/k8s.io/apiserver/pkg/admission/attributes.go`: request annotations are the admission-to-audit mechanism.
- `staging/src/k8s.io/apiserver/pkg/warning/context.go`: standard admission response warnings.
- `pkg/apis/admissionregistration` and `pkg/registry/admissionregistration`: API type, validation, policy/binding storage, authorization, and API-resource configuration examples.
- `pkg/credentialprovider/secrets/secrets.go` and `pkg/kubelet/images/image_manager.go`: existing pull-secret parsing and kubelet credential precedence, which must be adapted carefully rather than importing kubelet runtime paths into apiserver code.
- `pkg/features`: feature-gate declarations; API group resource configuration must follow the gate.
- `go.mod` and `vendor/modules.txt`: no OCI registry or Sigstore verification dependency is currently present.

## Unresolved Clarifications

None. The feature spec provides the required behavior and defaults. The exact compatible Sigstore module version is intentionally an implementation-time dependency review item because the repository requires dependency pinning and vendor updates through its scripts.
