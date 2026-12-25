# Implementation Plan: Cross-Namespace Secret Sharing

**Branch**: `001-secret-sharing` (no git branch exists yet; the checkout is detached at `d576041686e`) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-secret-sharing/spec.md`

## Summary

Add two namespaced alpha resources, `SecretExport` (owner side) and `SecretImport` (consumer side), in a new API group `sharing.k8s.io/v1alpha1`. A new kube-controller-manager controller, `secretsharing`, reconciles them: it watches source Secrets, namespaces and exports, writes local copies (pull imports, push copies) and refreshes remote imports from peer clusters over HTTPS. The whole feature sits behind the `CrossNamespaceSecretSharing` alpha gate (default off).

The approach copies the shape of the in-tree `EvictionRequestAPI` feature (`lifecycle.k8s.io`): an API group in staging, an internal type and validation under `pkg/apis`, a REST storage under `pkg/registry`, a controller under `pkg/controller`, a gate in `pkg/features`, and a controller descriptor in `cmd/kube-controller-manager`. Decisions behind this shape are in [research.md](./research.md).

## Technical Context

**Language/Version**: Go, the version pinned by the repository's root `go.mod` (no new Go version requirement).

**Primary Dependencies**: Existing in-tree packages only: `k8s.io/apimachinery`, `k8s.io/client-go` (informers, listers, workqueue, record), `k8s.io/apiserver` (registry, feature gates), `k8s.io/component-base/metrics`. No new third-party module. Remote fetch uses `net/http` with TLS config built from the peer's CA. Any new `go.mod` entry would go through `hack/pin-dependency.sh` and `hack/update-vendor.sh`.

**Storage**: etcd, through the standard registry storage for the two new resources (`secretexports`, `secretimports`). Shared data lives in ordinary Secrets and ConfigMaps. No new storage format and no storage migration (FR-040).

**Testing**: Go unit tests (`make test WHAT=./pkg/controller/secretsharing`), validation and registry unit tests, integration tests under `test/integration/secretsharing` (same style as `test/integration/evictionrequest`), and a small e2e suite under `test/e2e/` for the in-cluster path once the alpha is wired.

**Target Platform**: Linux control plane (kube-apiserver and kube-controller-manager). No node component changes.

**Project Type**: Kubernetes control-plane feature: API types, REST storage, validation, controller, feature gate, and generated clients/OpenAPI.

**Performance Goals**: A source change reaches every local copy within 60 s at the 99th percentile in one cluster (FR-016, SC-001). Remote imports refresh every 60 s by default and within 2 min of a source change (FR-017, SC-001). Push copies into 4,000 namespaces complete without a window in which an existing copy is missing (SC-002). The design uses informer events plus a 10-minute resync backstop, not polling per object.

**Constraints**:
- Secret values never appear in events, metrics labels, status, or remote error messages (FR-029, FR-034, FR-036).
- Removing a consumer or deleting an export never deletes or rewrites a local copy (FR-019, FR-020, FR-022).
- Pull imports never overwrite an unmanaged object; push exports adopt it (FR-023).
- The peer endpoint is reachable only with a cluster identity the peer authenticated, and only for namespaces listed for that cluster (FR-025, FR-027).
- With the gate off, the resource types are not served and the controller is not started (FR-037).

**Scale/Scope**: Up to 4,000+ target namespaces per push export; tens of exports and imports per namespace is not expected; 22 peer clusters in the reference fleet. Alpha scope only: v1alpha1, Pull and Push, Secret and ConfigMap representations, operator-set excluded namespaces, remote imports. Beta items (ServiceAccount consumers, multi-version) are out of scope.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (placeholders such as `[PRINCIPLE_1_NAME]`). It defines no principles, so no constitution gate can be evaluated. The gates below come from the repository's `AGENTS.md` and are the ones this plan applies:

| Gate (source) | Status | How the plan satisfies it |
|---|---|---|
| Generated files are never hand-edited (`AGENTS.md`) | PASS | API types, deepcopy, conversion, protobuf, OpenAPI, clients and swagger are produced with `make update`. No `zz_generated.*` or `generated.pb.go` edits. |
| No `go mod tidy`; module changes via `hack/pin-dependency.sh` and `hack/update-vendor.sh` (`AGENTS.md`) | PASS | No new module is planned. If one appears, the pin and vendor scripts are used. |
| Staging is the source of truth for `k8s.io/*`; staging never imports `k8s.io/kubernetes` (`AGENTS.md`) | PASS | Public types go in `staging/src/k8s.io/api/sharing/v1alpha1` and `staging/src/k8s.io/apimachinery` is not touched. Internal code under `pkg/` imports staging, not the reverse. |
| License header on every new `.go` file (`AGENTS.md`) | PASS | Applied to all new files, copied from `hack/boilerplate/boilerplate.go.txt`. |
| Tests for behavior, not coverage padding (`AGENTS.md`) | PASS | Tests are listed per component in the tasks phase, targeting the FRs and success criteria. |
| Feature gate, default off in alpha (FR-037) | PASS | `CrossNamespaceSecretSharing`, alpha, default `false`. |
| Operate with least privilege (FR-031) | PASS WITH RISK | The controller needs cluster-wide read on Secrets and namespaces. See Complexity Tracking. |
| Remote auth never grants default roles (FR-027) | PASS | Peer endpoint authorization is an explicit identity-plus-list check in the handler; no RBAC binding is shipped for it. |

Re-check after Phase 1 (Design): PASS. The design adds no gate violation beyond the two items in Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-secret-sharing/
├── spec.md                       # Feature specification (input)
├── plan.md                       # This file (/speckit-plan output)
├── research.md                   # Phase 0 output: decisions and alternatives
├── data-model.md                 # Phase 1 output: resources, fields, states
├── quickstart.md                 # Phase 1 output: how to validate end to end
├── contracts/
│   ├── secretsharing-api.md      # Phase 1 output: API surface, status, reasons
│   └── peer-share-endpoint.md    # Phase 1 output: cluster-to-cluster fetch contract
├── checklists/
│   └── requirements.md           # Existing spec quality checklist
└── tasks.md                      # Produced by /speckit-tasks, not by this step
```

### Source Code (repository root)

Paths are real Kubernetes tree locations, modelled on the `lifecycle.k8s.io` EvictionRequest feature.

```text
staging/src/k8s.io/api/sharing/v1alpha1/
├── types.go                      # SecretExport, SecretImport, specs, statuses (public)
├── register.go                   # GroupName "sharing.k8s.io", AddToScheme
├── doc.go                        # +k8s:deepcopy-gen, +groupName, +protobuf markers
└── (generated: deepcopy, protobuf, swagger doc)

pkg/apis/sharing/
├── types.go                      # Internal types
├── register.go                   # Internal scheme registration
├── install/install.go            # Installs group into the API scheme
├── fuzzer/fuzzer.go              # Round-trip fuzzing
├── v1alpha1/                     # Defaulting, conversion, field-label hooks
└── validation/
    ├── validation_secretexport.go
    ├── validation_secretimport.go
    └── validation_test.go

pkg/registry/sharing/
├── rest/storage_sharing.go       # Wires resource storage; gated by feature gate
├── secretexport/{strategy.go,storage/storage.go}
└── secretimport/{strategy.go,storage/storage.go,create_check.go}
    # create_check.go: creation-time consumer check (FR-012, FR-013, FR-024)

pkg/controller/secretsharing/
├── doc.go
├── controller.go                 # Work queues, informers, reconcile loop
├── pull.go                       # Pull import render + write
├── push.go                       # Push copy fan-out, adoption (FR-023)
├── remote.go                     # Peer fetch: client, redirects, error shaping
├── status.go                     # Export status, Synced conditions, events
├── render.go                     # Key selection, key mapping, Secret/ConfigMap shaping
├── consumers.go                  # Consumer-set union, exclusions, bootstrap window
├── metrics/metrics.go            # Counters/histograms, no names or values as labels
└── *_test.go

pkg/controller/secretsharing/peerserver/   # Serves the peer endpoint (FR-025..FR-027)
    ├── handler.go
    └── handler_test.go

pkg/features/kube_features.go     # CrossNamespaceSecretSharing gate (alpha, default off)
pkg/kubeapiserver/default_storage_factory_builder.go  # Register sharing.k8s.io resources
pkg/kubeapiserver/options/      # --secret-sharing-excluded-namespaces (kube-apiserver side)
cmd/kube-controller-manager/names/controller_names.go # SecretSharingController name
cmd/kube-controller-manager/app/controller_descriptor.go  # Descriptor registration
cmd/kube-controller-manager/app/secretsharing.go           # Constructor, flags
cmd/kube-controller-manager/app/options/  # Resync, remote refresh, excluded namespaces, peer config

staging/src/k8s.io/kubectl/pkg/describe/describe.go  # describe for SecretExport/SecretImport
pkg/printers/internalversion/printers.go             # table columns (no values)

test/integration/secretsharing/
├── main_test.go
├── secretsharing_test.go         # Gate off/on, pull/push, removal, adoption, ExportMissing
└── remote_test.go                # Two in-process API servers, peer endpoint auth

test/e2e/secretsharing/           # Alpha smoke: pull, rotation, push label add
```

**Structure Decision**: Single Kubernetes feature spread across the standard in-tree layers (staging API, `pkg/apis`, `pkg/registry`, `pkg/controller`, `cmd/kube-controller-manager`). The controller runs in kube-controller-manager, not in kube-apiserver, so reconciliation load and the cluster-wide Secret informers stay out of the API server. Only the create-time consumer check and the peer endpoint run in kube-apiserver, because FR-012 needs a rejection at creation and FR-025 needs a serving endpoint. Peer data is fetched by the importing cluster's controller and never by a consumer's token.

## Complexity Tracking

> Fill ONLY if Constitution Check has violations that must be justified

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Controller holds cluster-wide `get/list/watch` on Secrets and ConfigMaps, plus `create/update/delete` on them in consuming namespaces (FR-031 risk) | Rotation within 60 s needs an informer over source Secrets in any namespace, and push copies must be written wherever a label matches. Namespace-scoped RBAC cannot express "any namespace with a label". | Per-namespace informers created on demand were rejected: they cannot observe new namespaces or label changes without a cluster-wide namespace watch, and they would still need cluster-wide Secret write for push. The controller's ClusterRole is the cost; it is limited to the verbs above and is the same trust level as the existing replicator controllers the feature replaces. |
| `kube-apiserver` runs a cross-object lookup at SecretImport create (export and namespace) | FR-012 and SC-004 require the rejection at creation, not later in status. | Validating in the controller only would accept the object and report later, which the spec forbids. A `ValidatingAdmissionPolicy` cannot read the export. The check reads through the apiserver's shared informers, the same pattern used by existing admission plugins. |
| A second `kube-apiserver` flag (`--secret-sharing-excluded-namespaces`) mirrors the controller-manager flag | The bootstrap window and the excluded list (FR-038, Edge Cases) must agree at creation time and in the controller. | Leaving the excluded list only in the controller lets an excluded namespace create an import that then reports `NotAConsumer`; that conflicts with SC-004. Operators must set the same value on both components. If they differ, the failure is visible rather than silent: the apiserver check may admit an import that the controller later marks `NotAConsumer`. |
