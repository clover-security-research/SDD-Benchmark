# Implementation Plan: Cross-Namespace Secret Sharing

**Branch**: `001-cross-namespace-secret-sharing` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-cross-namespace-secret-sharing/spec.md`

## Summary

Add a first-party, alpha Kubernetes API for namespace owners to publish selected Secret data through `SecretExport` objects and for consumers to request namespace-local Secret or ConfigMap copies through `SecretImport` objects. API-server admission synchronously enforces local owner policy; the remote content endpoint enforces peer and consumer policy before returning any values. A kube-controller-manager controller maintains authorized local and pushed copies, status, and last-known-good data. Remote pulls use an authenticated export-content subresource and an operator-configured peer table. The API and controller are disabled by default behind the `SecretSharing` feature gate.

## Technical Context

**Language/Version**: Go, using the version pinned by this Kubernetes checkout

**Primary Dependencies**: Kubernetes API machinery, `client-go` typed clients/informers/workqueues, apiserver admission and REST storage, kube-controller-manager controller framework; no new external runtime dependency

**Storage**: Kubernetes API objects in the configured API server storage (etcd); materialized Secret or ConfigMap copies stored in the consumer namespace

**Testing**: Go unit tests for validation, admission, transport, and reconciliation; API integration tests for storage/admission/status behavior; feature-gate and compatibility verification using repository workflows

**Target Platform**: Kubernetes control plane and Linux-based kube-controller-manager; consumers use the Kubernetes API and standard `kubectl`

**Project Type**: First-party Kubernetes API group, API-server integration, controller-manager controller, and generated client surfaces

**Performance Goals**: Local pull and push updates within 60 seconds at p99; remote refresh at least every 60 seconds and update within two minutes at p99; support distribution to 4,100 eligible namespaces; remote redirects capped at three

**Constraints**: Alpha and disabled by default; namespace-level authorization; no shared values in status, events, logs, errors, or metric labels; retain last successful material on source/peer failure; do not accept consumer-supplied peer URLs or credentials; honor the default excluded namespaces; preserve existing target object identity during adoption

**Scale/Scope**: Two namespaced API resources and status subresources in `secretsharing.k8s.io/v1alpha1`; local pull, namespace-opt-in push, and remote pull; no ServiceAccount-scoped policies, cross-cluster push, or workload changes

## Constitution Check

The checked-in `.specify/memory/constitution.md` still contains only placeholder headings and example text, so it establishes no project-specific principles or gates. The repository instructions and existing Kubernetes conventions provide the applicable checks:

- **API ownership and generation**: public types belong under `staging/src/k8s.io/api`; internal types, validation, conversion, install, and REST storage follow existing first-party API patterns. Generated files are produced with repository generators, never hand-edited.
- **Security and least disclosure**: authorization is checked before material is returned and again before reconciliation writes; controllers never copy a value into status or diagnostics. Peer endpoints and trust are operator controlled.
- **Feature lifecycle**: the alpha API and controller are unavailable unless `SecretSharing` is enabled; the gate defaults to false and is registered in the versioned feature gate machinery.
- **Repository workflow**: preserve Go boilerplate, staging source-of-truth rules, focused package layout, and Kubernetes tests/verification conventions.

**Gate result**: PASS against available repository constraints. No constitution-defined gates can be evaluated because the constitution is unfilled. The design does add a new API group, admission integration, controller, and peer transport; these are required by the specification and are described in Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-cross-namespace-secret-sharing/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── api-contract.md
└── tasks.md                 # Created by the separate tasks step
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/secretsharing/v1alpha1/  # Public API types and generated API artifacts
staging/src/k8s.io/client-go/kubernetes/        # Generated typed client additions
staging/src/k8s.io/client-go/informers/         # Generated informer additions
staging/src/k8s.io/client-go/listers/           # Generated lister additions
pkg/apis/secretsharing/                         # Internal types, scheme, conversion, validation, install
pkg/registry/secretsharing/                     # REST storage, strategies, status and content subresources
pkg/admission/plugin/secretsharing/             # Import authorization admission
pkg/kubeapiserver/options/plugins.go             # Admission plugin registration
pkg/kubeapiserver/admission/                    # Admission initializer and API-server wiring
pkg/controlplane/apiserver/apis.go               # API group installation
pkg/controller/secretsharing/                   # Local/push/remote reconciliation and bounded peer client
pkg/features/kube_features.go                   # SecretSharing alpha feature gate
cmd/kube-controller-manager/app/                # Feature-gated controller descriptor and wiring
staging/src/k8s.io/kube-controller-manager/config/v1alpha1/ # Operator peer and exclusion configuration
pkg/controller/apis/config/                     # Internal controller-manager configuration
pkg/printers/internalversion/                   # Safe status columns for kubectl get
```

**Structure Decision**: Implement this as a built-in API group, following first-party API group patterns such as `storagemigration`, rather than as an independently installed CRD. This is needed for a Kubernetes feature gate, native API discovery/storage, built-in admission, and generated client support. Generated clients, deepcopy, OpenAPI, conversion, protobuf, and lifecycle artifacts must come from `make update` and the relevant generators; exact generated outputs depend on the final API definitions.

## Complexity Tracking

| Addition | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Built-in API group with status and content subresources | The feature must be disabled by a Kubernetes feature gate, use native discovery/RBAC/status, and expose only policy-filtered data to remote peers. | A controller-only convention over core Secrets cannot provide declarative owner policy, import status, or a safe remote content boundary. A CRD would require separately installed schemas/controllers and does not satisfy the first-party feature-gate integration as directly. |
| Admission authorization plus controller-side revalidation | Imports must be rejected when the owner has not authorized the namespace; revalidation prevents stale policy or forged objects from causing a copy. | Controller-only rejection would accept the object and report a later failure, which does not meet FR-007 and its rejection scenario. |
| Operator peer configuration and bounded remote transport | The checkout has no reusable peer-cluster abstraction; remote imports need trusted endpoints and identities without allowing consumers to select arbitrary destinations. | A consumer-provided URL or kubeconfig creates an SSRF and credential-exposure path. |

