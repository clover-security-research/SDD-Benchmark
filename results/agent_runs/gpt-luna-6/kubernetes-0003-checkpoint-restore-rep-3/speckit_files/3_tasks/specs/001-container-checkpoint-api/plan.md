# Implementation Plan: Container Checkpoint API

**Branch**: `001-container-checkpoint-api` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-container-checkpoint-api/spec.md`

## Summary

Add a built-in alpha `checkpoint.k8s.io/v1alpha1` API for namespaced `ContainerCheckpoint` and `CheckpointStore` objects and a cluster-scoped `ClusterCheckpointStore`. A control-plane controller will reconcile capture, import, store health, expiry, retention, and migration requests. Kubelet will stage the archive locally and call the existing CRI checkpoint/restore methods; a registry client will transfer the archive directly between the node and an OCI registry. Pod containers gain a `restoreFrom` reference, while a thin kubectl command group supports create, import, inspect, and digest-verified download. All API and node behavior is gated by the existing `ContainerCheckpoint` feature gate, which is alpha and off by default.

## Technical Context

**Language/Version**: Go 1.27, matching the repository `go.mod`.

**Primary Dependencies**: Kubernetes API machinery, client-go informers/workqueues used by in-tree controllers, kubelet and CRI runtime v1 APIs; ORAS Go v3 as the OCI artifact client candidate. Pin and vendor dependencies only through `hack/pin-dependency.sh` and `hack/update-vendor.sh`.

**Storage**: Built-in API objects persisted through the apiserver's configured storage. Checkpoint archives are OCI artifacts in the configured registry. Registry credentials live in Kubernetes Secrets referenced by a store and never in checkpoint status.

**Testing**: Go unit tests for API validation, controller state transitions, registry client behavior, kubelet/CRI handoff, and kubectl commands; apiserver and kubelet integration tests; node e2e coverage for supported runtimes. Generated API artifacts are produced by repository generators, not hand-edited.

**Target Platform**: Linux nodes with a CRI runtime that implements compatible checkpoint and restore operations; Kubernetes control plane and kubectl clients. Windows is out of scope for this alpha unless existing CRI support demonstrates otherwise.

**Project Type**: Kubernetes monorepo, with staged public APIs, apiserver storage, controller-manager reconciliation, kubelet integration, and kubectl commands.

**Performance Goals**: Store readiness reflects changes within 60 seconds. The partner warm-start target is 95% of successful restores ready within 14 seconds. The default archive limit is 64 GiB; the implementation must enforce the configured limit while streaming and must not buffer whole archives in memory.

**Constraints**: Preserve runtime-defined archive bytes and compatibility; normal capture leaves the source running; migration stops it only after durable upload; never capture `policy: Never`; restore failure cannot fall back to cold start. Pod volumes and destination credentials are not in the archive. Cross-namespace restore follows the spec's Pod-create authorization model. Secret values and archive contents must not appear in API status, logs, or errors.

**Scale/Scope**: Three API resources, one Pod container reference, one alpha feature gate, capture/import/restore and lifecycle controllers, kubelet/CRI integration, registry transfer and probing, RBAC/bootstrap roles, kubectl workflows, and opt-in Job preemption migration. This design does not add live migration or checkpoint volumes.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` contains only the untouched Spec Kit placeholder text (`[PRINCIPLE_*]`, `[SECTION_*]`, and `[GOVERNANCE_RULES]`); it defines no ratified principles, constraints, or gates. Therefore there are no constitution-specific violations to evaluate. The design follows the repository instructions supplied for this checkout: staged APIs are source of truth, generated files are generator-owned, Go files require boilerplate, and dependency updates use the repository scripts. **Gate: PASS (no ratified constitution rules to violate).**

Post-design re-check: the design uses the standard staged API and apiserver layers, existing CRI checkpoint/restore calls, normal Kubernetes controller and RBAC integration, and generated artifacts. No constitution rules are available to assess; repository constraints remain applicable. **Gate: PASS.**

## Project Structure

### Documentation (this feature)

```text
specs/001-container-checkpoint-api/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── api-contract.md
└── tasks.md                 # Phase 2; not created by this command
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/checkpoint/v1alpha1/      # versioned public resource types
staging/src/k8s.io/api/core/v1/                   # Pod container restoreFrom field
pkg/apis/checkpoint/                              # internal types, conversion, validation, install
pkg/registry/checkpoint/                          # REST storage for checkpoint and store resources
pkg/controller/checkpoint/                       # lifecycle, store health, cleanup, Job migration
pkg/kubelet/checkpoint/                           # node-side staging, CRI calls, registry transfer
pkg/checkpoint/registry/                          # OCI artifact push, pull, probe, digest verification
pkg/features/                                     # existing ContainerCheckpoint gate lifecycle
cmd/kube-controller-manager/app/                 # controller wiring
pkg/kubeapiserver/                                # API group installation and feature-gate integration
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/  # built-in roles and bindings
staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/    # kubectl checkpoint command group
test/integration/                                 # API/controller/kubelet integration coverage
test/e2e_node/                                    # runtime checkpoint/restore scenarios
```

**Structure Decision**: Extend Kubernetes' in-tree API machinery and component layout. Use the built-in API group `checkpoint.k8s.io/v1alpha1`, not CRDs, because the feature requires apiserver validation/storage, kubelet and workload-controller integration, a core Pod field, and cluster bootstrap RBAC. Keep the registry implementation behind a narrow internal interface so controller and kubelet tests can use fakes.

## Complexity Tracking

No constitution violation is recorded because the repository constitution is an unfilled template. The multi-component design is required by the feature's built-in API, Pod restore path, and node-local CRI boundary.
