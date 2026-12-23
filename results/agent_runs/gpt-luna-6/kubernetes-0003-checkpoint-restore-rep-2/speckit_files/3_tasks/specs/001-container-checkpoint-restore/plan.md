# Implementation Plan: Container Checkpoint and Restore

**Branch**: `001-container-checkpoint-restore` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-container-checkpoint-restore/spec.md`

## Summary

Add an alpha in-tree Kubernetes API for namespaced container checkpoints and team stores, plus a cluster-scoped default store. API-server admission and checkpoint controllers will enforce opt-out, authorization, lifecycle, retention, and cross-namespace restore rules. A controller will coordinate the existing node-local CRI checkpoint capability, stream archives through a restricted kubelet interface, and push or pull OCI artifacts. Kubelet will integrate the existing CRI `CheckpointPod` and `RestorePod` calls into Pod sync, preserving runtime pre-start and container-start ordering. A `kubectl checkpoint` command will create, import, inspect, and download verified archives. Details and decisions are in [research.md](research.md).

## Technical Context

**Language/Version**: Go 1.27 (repository `go.mod`); API definitions and generated clients follow Kubernetes staging conventions.

**Primary Dependencies**: Existing Kubernetes API machinery, client-go informers/workqueues, kubelet CRI interfaces, and ORAS Go v3 for OCI registry artifact push/pull. Add dependency changes only through `hack/pin-dependency.sh` and `hack/update-vendor.sh`.

**Storage**: Three API resources persisted through kube-apiserver storage/etcd: namespaced `ContainerCheckpoint`, namespaced `CheckpointStore`, and singleton cluster-scoped `ClusterCheckpointStore` named `default`. Archive bytes are stored as OCI artifacts in the selected registry. Team-store credentials are namespace-local Secrets; default-store credentials are held in `kube-system` and managed by cluster operators. Kubelet uses a restricted temporary directory for archive transfer and removes it after use.

**Testing**: Kubernetes Go unit tests for API validation, registry handling, controllers, CLI, and kubelet; API/integration tests for admission, status transitions, retention and archive subresources; runtime-backed e2e tests for capture, restore, migration, and digest-verified download.

**Target Platform**: Kubernetes control plane and Linux nodes with a CRI runtime that implements compatible `CheckpointPod` and `RestorePod` operations. Device state remains runtime/plugin dependent. Alpha API and reconciliation require the new gate and the existing `ContainerCheckpoint` gate.

**Project Type**: Kubernetes monorepo: in-tree versioned API, API-server storage/admission, controllers, kubelet/runtime integration, client-go generation, and kubectl command.

**Performance Goals**: Store checks report readiness and failures within 60 seconds of a configuration change. The warmed match-server restore target is median ready time ≤14 seconds. Archive operations stream with bounded memory; an optional cluster-configured size limit is enforced before registry commit and before restore. Registry errors retain at most 1 KiB of response content.

**Constraints**: `CheckpointRestore` is Alpha and disabled by default; it is usable only when `ContainerCheckpoint` is enabled. No archive may be produced for policy `Never`. A migration source is stopped only after the archive has been committed and verified. Registry credentials and archive contents must not appear in API status, events, logs, or command output. Volumes are not archived. Generated files are updated with repository generators; never hand-edit generated files or `go.mod`/`go.work`.

**Scale/Scope**: Three checkpoint API resources and one Pod container reference; controller-managed store probes at ≤60-second intervals, capture/import/retention workqueues, a streamed archive interface, and a CLI workflow. Archive capacity and throughput depend on configured registry and runtime limits; the API provides a configurable maximum archive size rather than assuming a workload-independent fixed archive size.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only unfilled template placeholders and defines no ratified principles or gates. The repository instructions supplied for this checkout govern: keep changes focused, use staging as the source of truth for `k8s.io/*`, regenerate generated code with repository targets, manage dependencies with the pin/vendor scripts, and include Go boilerplate in new Go files.

**Pre-research gate**: PASS. No ratified constitution rule conflicts with the feature. The broad API/control-plane/kubelet surface is necessary to provide the specified API, safe node execution, archive transfer, restore, and lifecycle behavior; Kubernetes' existing API and controller patterns keep it within one repository project.

**Post-design gate**: PASS. The design preserves API machinery, generated-code, dependency, RBAC, and kubelet/runtime boundaries. No unjustified constitution violation identified.

## Project Structure

### Documentation (this feature)

```text
specs/001-container-checkpoint-restore/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── checkpoint-api.md
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/checkpoint/v1alpha1/       # public checkpoint/store API types
staging/src/k8s.io/api/core/v1/                    # Container checkpoint reference
staging/src/k8s.io/client-go/                      # generated clients, informers, listers
staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/     # create/import/download commands
pkg/apis/checkpoint/                               # internal API types, validation and conversion
pkg/apis/checkpoint/v1alpha1/                      # versioned API registration/conversion
pkg/registry/checkpoint/                            # REST storage and archive subresource
pkg/controller/checkpoint/                         # capture, import, store probe and retention
pkg/controller/job/                                 # explicit Job preemption checkpoint integration
pkg/kubelet/server/                                 # authorized internal archive transfer operation
pkg/kubelet/kuberuntime/                            # CRI checkpoint/restore lifecycle
pkg/kubelet/                                        # Pod sync and restore status/events
pkg/features/                                       # CheckpointRestore feature gate
pkg/controlplane/                                   # API group and REST storage registration
cmd/kube-controller-manager/app/                   # controller wiring and service permissions
cmd/kube-apiserver/app/                             # API group/version wiring where required
test/integration/checkpoint/                        # API/controller integration scenarios
test/e2e/checkpoint/                                # runtime-backed end-to-end scenarios
```

**Structure Decision**: Extend the in-tree Kubernetes API and existing kube-apiserver, kube-controller-manager, kubelet, client-go, and kubectl projects. Register a new `checkpoint.k8s.io/v1alpha1` group using normal staged API/internal API/REST storage patterns; add only the required Pod container reference to core/v1. Use generated API clients and schemas from repository generators.

## Complexity Tracking

No constitution violations require an exception.
