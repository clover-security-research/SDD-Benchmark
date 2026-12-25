# Implementation Plan: Image signature and attestation verification

**Feature identifier** `001-image-verification-policy` · **Checkout** detached HEAD · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Add an opt-in kube-apiserver validating admission plugin and two built-in policy resources. A binding activates verification for Pods in its namespace. The plugin resolves each selected image, verifies digest-bound evidence, and combines all binding decisions before returning one admission response. The submitted image stays unchanged. Verification of a mutable tag describes its admission-time digest only.

## Technical context

| Area | Design |
|---|---|
| Language and platform | Go 1.27 per go.mod, Kubernetes control plane. Use the checkout's API machinery with the specified Alpha, disabled-by-default semantics. |
| Dependencies | Kubernetes admission, authorization, audit, client-go informers, component-base metrics, CEL, registry transport and Sigstore verification libraries. See [dependency decisions](research.md). |
| Storage | Built-in resources in etcd through generic registry stores. Existing Secrets, ServiceAccounts and ConfigMaps plus optional TrustBundle CRDs. Bounded in-memory cache per apiserver. |
| Performance and scope | One cancellable 10s budget across authorization-related registry reads, resolution, evidence and trust services. Group duplicate work within a request. Five-minute definitive cache default. Index bindings by namespace and bound evidence sizes, candidate counts, concurrency and cache entries. Limit exhaustion is indeterminate, never evidence of compliance. |
| Testing | Table-driven Go tests, fake clocks and TLS services, real apiserver/etcd integration and generated API compatibility checks. No node component. |

## Constitution check

Before research, the constitution file contained unratified template text and supplied no enforceable principles. Repository contributor instructions govern implementation. After design, the external API is rooted in staging, Kubernetes-specific admission stays in the root module, and generation uses repository scripts. Include license headers and focused tests. Both checks pass with no exceptions.

## Project structure

| Area | Implementation location and responsibility |
|---|---|
| API | New staging/src/k8s.io/api/policyverification/v1alpha1 and pkg/apis/policyverification for versioned types, internal types, defaults, conversions, validation and scheme installation. Generate OpenAPI, protobuf, clients, listers, informers and apply configurations. |
| Serving | New pkg/registry/policyverification for REST strategies and stores. Install the provider and disabled-by-default group version in pkg/controlplane/instance.go, register scheme imports and aggregation priority in pkg/controlplane. |
| Startup | pkg/features, pkg/kubeapiserver/options/plugins.go and cmd/kube-apiserver/app/options for versioned gate, plugin registration/order, flags and validated config injection. Gate disabled prevents API and plugin activity. |
| Admission | New plugin/pkg/admission/imageverification for initialization, matching, parameter resolution, protected writes, verifier adapters, cache, audit and metrics. Use informer readiness before enforcing policy; stale/uninitialized configuration must not silently look like an empty binding list. |
| Trust distribution | New examples/imageverification for namespaced and cluster CRD manifests, sample bindings, and operator RBAC. Use dynamic informers for installed bundle kinds. |
| Validation | Package unit tests and a new test/integration/apiserver/imageverification suite. Use test/integration/apiserver/cel as the real-server precedent. |
| Design documents | [Research](research.md), [data model](data-model.md), [API and runtime contract](contracts/image-verification.md), [validation guide](quickstart.md). |

## Implementation sequence

1. Establish the API/storage boundary, scheme and opt-in startup path. Test discovery with gate/runtime configuration combinations, object round trips, namespace isolation, authorizer checks and field-specific errors (FR-001–003, 007, 016).
2. Build the request evaluator against deterministic verifier interfaces. Match policy then binding using admissionregistration matching conventions and walk the full resulting Pod spec with pkg/apis/core/pods.VisitContainersWithPath. Cover create, ordinary updates and all spec-bearing Pod subresources including ephemeralcontainers, resize and dynamic when present. Ignore status, connect, other payloads and workload templates. Resolve effective parameters before evaluating evidence (FR-003–008, 017).
3. Add authenticated repository reads, both discovery formats, signature/provenance verification, private endpoint handling and cache isolation. Pin dependencies using hack/pin-dependency.sh and hack/update-vendor.sh. Exercise the security and cancellation boundaries with TLS fixtures before exposing network calls through admission (FR-005–012, 014).
4. Integrate result aggregation, warnings, metrics and audit including skipped evaluations. Validate rollout and key rotation through the real API. Run make update for generated assets and review the generated diff and API/feature-gate fixtures (FR-012–017, SC-001–005).

