# Implementation Plan: Cross-Namespace Secret Sharing

**Branch**: `001-secret-sharing` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-secret-sharing/spec.md`

## Summary

Add an opt-in native Kubernetes API for `SecretExport` and `SecretImport` in `sharing.k8s.io/v1alpha1`, backed by API-server storage, create-time import authorization, and informer-driven reconciliation in kube-controller-manager. Local pull and push synchronization use the existing Secret, ConfigMap, Namespace, and API machinery clients. A separately configured peer client and filtered export content subresource support remote pull imports. The controller writes only selected data, reports value-free status and metrics, and leaves materialized targets intact when the feature gate is disabled.

## Technical Context

**Language/Version**: Go 1.27.0 (repository `go.mod`)

**Primary Dependencies**: Kubernetes `apimachinery`, `apiserver`, `client-go`, component-base feature gates, and existing kube-controller-manager/controller patterns. Do not add controller-runtime.

**Storage**: Standard kube-apiserver REST storage backed by the configured Kubernetes storage backend (etcd in normal deployments); target data remains in core/v1 Secrets or ConfigMaps.

**Testing**: Go unit tests for API validation, admission, and reconciliation; kube-apiserver and controller-manager integration tests for storage, status, lifecycle, and feature-gate behavior; end-to-end coverage for local and peer flows.

**Target Platform**: kube-apiserver and kube-controller-manager supported platforms in this checkout; no new runtime or node agent.

**Project Type**: Kubernetes control-plane API and controller in the Go monorepo.

**Performance Goals**: Local source changes converge to materialized targets within 60 seconds at p99; remote imports refresh at least every 60 seconds and converge within 2 minutes at p99. The controller uses watch events and rate-limited workqueues rather than polling-only synchronization.

**Constraints**: Alpha feature gate `SecretSharing` is off by default and must be enabled consistently in kube-apiserver and kube-controller-manager. Turning it off stops reconciliation without deleting targets. Shared values must not appear in status, Events, logs, or metric labels. Peer endpoints are operator-configured HTTPS endpoints with optional trust roots, bounded redirects, and request timeouts. Generated API files are read-only and must be produced with `make update`; Go dependency files must not be hand-edited.

**Scale/Scope**: One in-tree API group, two namespaced resources, API admission/storage and client generation, a local pull/push controller, peer import transport, generic kubectl CRUD/status support, and aggregate observability. No feature-specific hard consumer cap is introduced in alpha; consumer status size and queue throughput must be measured against pilot-cluster scale.

## Constitution Check

The repository constitution is still the unfilled Spec Kit template: it contains placeholder principles and governance text, so it establishes no ratified project gates. The supplied repository instructions do establish applicable constraints: Go/Kubernetes conventions, staging as the `k8s.io/*` API source of truth, generated files via `make update`, focused changes, and no `go mod tidy`.

**Pre-design gate: PASS** — the native API/control-plane approach follows those repository conventions. No constitution-defined principle is available to check beyond them.

## Project Structure

### Documentation (this feature)

```text
specs/001-secret-sharing/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── sharing.k8s.io-v1alpha1.yaml
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/sharing/v1alpha1/             # External API types and generated API artifacts
staging/src/k8s.io/client-go/kubernetes/typed/sharing/ # Typed clients, informers, and listers
pkg/apis/sharing/                                    # Internal types, scheme install, conversion/defaulting
pkg/registry/sharing/                                # SecretExport and SecretImport REST storage/strategies
pkg/admission/plugin/secretsharing/                  # Create-time import authorization and export UID binding
pkg/controller/secretsharing/                        # Local pull/push and remote import reconciliation
pkg/features/                                        # SecretSharing feature gate
cmd/kube-controller-manager/app/                    # Feature-gated controller descriptor and wiring
pkg/controlplane/                                    # API group and REST storage installation
staging/src/k8s.io/controller-manager/config/        # Operator peer and namespace-exclusion configuration
staging/src/k8s.io/kubectl/                           # No feature-specific command required for alpha;
                                                     # use generic apply/get against discovered API resources
test/integration/secretsharing/                      # API, admission, controller, and lifecycle integration coverage
```

**Structure Decision**: Implement as a built-in Kubernetes API and kube-controller-manager controller. Staged API definitions live in `staging/src/k8s.io/api`; generated clients and artifacts are produced through repository generators. REST storage and admission make the resources part of the API server. A controller under `pkg/controller` follows existing informer/workqueue conventions and is wired through the controller descriptor. Generic `kubectl apply`, `kubectl get`, and discovery handle resource creation and status inspection without a new CLI grammar.

## Design Gates

- API resources and controller are both disabled unless `SecretSharing` is explicitly enabled.
- Admission binds each local import to the source export UID and checks consumer eligibility before accepting creation. Existing imports remain bound and continue syncing when consumer rules later change.
- Export references are immutable. Recreating an export with the same namespace/name does not rebind existing imports.
- Pull targets are owned by their same-namespace `SecretImport`; export deletion marks imports failed and retains last successful targets. Push targets carry export UID ownership markers and are removed when the export is deleted or the namespace ceases to be eligible. Neither path deletes an unrelated or differently controlled object.
- Same-kind pre-existing targets are adopted and updated in place. A different-kind target, or a target controlled by another object, produces a conflict.
- Only selected data and required Secret type information are copied. Targets are mutable so future source rotations can be applied. ConfigMap-compatible UTF-8 values go to `data`; opaque bytes go to `binaryData`.
- The peer endpoint returns only selected export content after authenticating the configured peer and checking the export's remote namespace allowlist. The operator-managed peer configuration binds endpoint, trust roots, and client identity; import objects name a configured peer rather than supplying arbitrary URLs.
- Status contains conditions, timestamps, source identity/resource version, per-consumer synchronization summaries, and aggregate counts. Metrics use bounded labels (mode, representation, and outcome), never Secret values, namespace names, or object names.

## Constitution Check (Post-design)

**Post-design gate: PASS** — design remains aligned with the explicit Kubernetes repository constraints. The API server storage, admission, peer endpoint, and high-privilege controller are justified by native API discovery, synchronous authorization, cross-cluster requirements, and target lifecycle semantics. The constitution remains an unfilled template, so no additional ratified gates can be evaluated.

## Complexity Tracking

No constitution-defined violations. The multi-component design follows from the required native Kubernetes API, authorization, reconciliation, and peer-cluster behavior.
