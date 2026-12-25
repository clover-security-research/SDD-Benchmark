# Implementation Plan: Container Checkpoint & Restore API

**Branch**: `001-checkpoint-restore-api` (no git branch exists yet; the current checkout is detached at `d576041686e`) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-checkpoint-restore-api/spec.md`

## Summary

Turn the node-local container checkpoint into a namespaced, API-driven capability. A user creates a `ContainerCheckpoint` for a running container. The kubelet captures it, pushes the archive to a namespace or default `CheckpointStore`, and reports digest, size, and summary. A Pod can restore from it through a new `restoreFrom` field on its container, including from another namespace.

Technical approach (see [research.md](./research.md) for the evidence and alternatives):

- **API**: new in-tree alpha group `checkpoint.k8s.io/v1alpha1` (`ContainerCheckpoint`, `CheckpointStore`, `ClusterCheckpointStore`), plus `Container.restoreFrom` in core/v1. All gated by `ContainerCheckpointAPI` (alpha, off).
- **Capture**: kubelet calls CRI `CheckpointPod` with the one target container (D4). Uses the same format that CRI `RestorePod` consumes.
- **Transfer**: kubelet pushes and pulls archives with a pinned OCI registry client (D5). Node reads store credentials only for checkpoints assigned to it (S3).
- **Control plane**: kube-controller-manager gets two controllers: store probing (D6) and checkpoint lifecycle (D7). Lifecycle handles queueing, import, TTL, node loss, and deletion.
- **Restore**: kubelet's `SyncPod` waits for `Completed`, caches the archive by digest, calls CRI `RestorePod`, then starts containers (D9).
- **Download**: the API server streams the archive subresource (D11). `kubectl checkpoint` verifies digests.

## Technical Context

**Language/Version**: Go 1.27.0 (`go.mod`). Kubernetes in-tree code, staging modules under `staging/src/k8s.io/`.

**Primary Dependencies**: Existing: `k8s.io/apiserver`, `k8s.io/client-go`, `k8s.io/cri-api` and `cri-client`, `k8s.io/component-base` (feature gates, metrics), `k8s.io/kubectl`. New: one OCI registry client, pinned with `hack/pin-dependency.sh` (final choice: spike S2, candidate `github.com/google/go-containerregistry`). Not currently vendored.

**Storage**: etcd via the API server for `ContainerCheckpoint`, `CheckpointStore`, and `ClusterCheckpointStore`. Archives in OCI registries (the store). Node-local staging and cache under the kubelet root directory, `<kubelet-root>/checkpoints/{staging,cache}`.

**Testing**: `go test` unit tests (`make test WHAT=...`). Integration tests with `make test-integration WHAT=./test/integration/checkpoint`, using an in-process registry for store probes and transfers (`github.com/google/go-containerregistry/pkg/registry` if S2 selects that library). Node e2e (`make test-e2e-node FOCUS=Checkpoint`) with containerd 2.x. Cluster e2e tagged `[Feature:ContainerCheckpointAPI]`.

**Target Platform**: Linux control plane and nodes. Runtime: containerd 2.0 or later, or CRI-O 1.25 or later (FR-010). Windows nodes: out of scope.

**Project Type**: Kubernetes platform feature spanning the API server (new group and core field), kube-controller-manager (two controllers), kubelet (capture, transfer, restore), and kubectl (download and verify).

**Performance Goals**: Capture of a 5 GiB archive completes in under 2 minutes (SC-001). Restore reaches first request in 20 seconds or less for a warmed JVM-class workload (SC-002). Store probe completes within 10 seconds (FR-016) and runs every 60 seconds (FR-015). Store status updates within one probe interval of a fix (SC-005).

**Constraints**:
- Alpha, off by default (FR-042). With the gate off, existing behavior and the node endpoint are unchanged (SC-010).
- No new node-level RBAC (FR-041, SC-009).
- Archive limit 64 GiB default (configurable, FR-043).
- Archives are not altered after storing; digest is fixed for life (FR-026).
- Cross-namespace restore follows the PRD with no admission check (FR-030). The risk is recorded for sig-auth review before beta.

**Scale/Scope**: Not specified in the spec. Planning assumption: up to 10,000 `ContainerCheckpoint` objects and 500 stores per cluster. Confirm with sig-scalability before beta. Archive sizes: up to 64 GiB.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` still holds template placeholders, so it has no ratified principles. Gates come from the checked-in `AGENTS.md` (decision D1).

| Gate (source) | Result | Evidence |
|---------------|--------|----------|
| Generated files are not hand-edited; use `make update` (AGENTS.md) | PASS | Types, protobuf, deepcopy, conversion, openapi, clients, and validations are regenerated. Listed in Project Structure. |
| go.mod and vendor changed only via `hack/pin-dependency.sh` and `hack/update-vendor.sh` (AGENTS.md) | PASS (conditional) | One new dependency for the registry client. Pinned in the first implementation task. Spike S2. |
| Staging is source of truth for `k8s.io/*`; no `k8s.io/kubernetes` imports from staging (AGENTS.md) | PASS | API types go in `staging/src/k8s.io/api/checkpoint/`. Kubectl code goes in `staging/src/k8s.io/kubectl/`. Controllers, kubelet, and registry code go in `pkg/`. The kubectl plugin imports only staging packages. |
| License header on every new `.go` file (AGENTS.md) | PASS | Enforced by `hack/verify-boilerplate.sh`. |
| Focused, reviewable changes (AGENTS.md) | PASS (with justification) | Large change, split into phases with independent review (Phases below). Complexity Tracking lists each cross-cutting addition. |
| Tests added that cover behavior, not coverage (AGENTS.md) | PASS | Test plan targets FR and SC items. No coverage-only tests. |
| Alpha feature gate, off by default (spec FR-042) | PASS | `ContainerCheckpointAPI`, alpha 1.38, default false. |
| No node-level access added (spec FR-041, SC-009) | PASS | Role review test in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy`. NodeAuthorizer addition is limited to checkpoint-referenced store Secrets (S3). Flagged for sig-node review. |
| Error messages actionable and specific (AGENTS.md) | PASS | Error contract in `contracts/api.md` and `contracts/node-cri.md`. |
| Comments explain why, not what (AGENTS.md) | PASS | Reviewer checklist item. |
| No `NEEDS CLARIFICATION` left unresolved (speckit-plan gate) | PASS (with spikes) | All unknowns are resolved as decisions D1 to D14 in research.md. Three verification spikes (S1 to S3) must finish before implementation, and each is named in the task plan. Spikes are verification work, not open clarifications. |

**Post-design re-check (after Phase 1)**: PASS. The gates above were re-read against data-model.md and contracts/. No new violations. The only gate-relevant change after design is the node secret read (D5), which is already listed under Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-checkpoint-restore-api/
├── spec.md                  # Feature specification (input)
├── plan.md                  # This file (/speckit-plan output)
├── research.md              # Phase 0: decisions D1 to D14, spikes S1 to S3
├── data-model.md            # Phase 1: entities, states, validation
├── quickstart.md            # Phase 1: end-to-end validation guide
├── contracts/
│   ├── api.md               # Phase 1: API surface, errors, CLI, subresource
│   ├── node-cri.md          # Phase 1: capture, restore, CRI calls, cache
│   └── operations.md        # Phase 1: RBAC, events, metrics, audit, config
├── checklists/
│   └── requirements.md      # Spec quality checklist (existing)
└── tasks.md                 # Created by /speckit-tasks, not by this step
```

### Source Code (repository root)

Paths are real locations in this tree. Files marked *(generated)* are produced by `make update` and never edited by hand (AGENTS.md).

```text
staging/src/k8s.io/api/
├── checkpoint/v1alpha1/                 # NEW group: types.go, register.go, doc.go,
│   │                                    #   generated.proto, generated.pb.go (generated),
│   │                                    #   zz_generated.model_name.go (generated)
├── core/v1/types.go                     # MODIFIED: Container.RestoreFrom (+featureGate)
└── core/v1/generated.proto              # MODIFIED (generated)

staging/src/k8s.io/client-go/
└── applyconfigurations/, informers/, listers/, kubernetes/typed/checkpoint/  # NEW (generated)

staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/
├── download.go, verify.go               # NEW: kubectl checkpoint download|verify
└── *_test.go

staging/src/k8s.io/cri-api/              # UNCHANGED: CheckpointPod and RestorePod already defined

pkg/apis/checkpoint/
├── types.go, register.go, doc.go        # NEW: internal types
├── install/install.go                   # NEW
├── v1alpha1/                            # NEW: conversion, defaults (generated), register
├── validation/validation.go             # NEW: field validation, store rules
└── zz_generated.deepcopy.go (generated)

pkg/apis/core/validation/validation.go   # MODIFIED: restoreFrom validation
pkg/api/pod/util.go                      # MODIFIED: drop restoreFrom when gate is off

pkg/registry/checkpoint/
├── containercheckpoint/                 # NEW: strategy.go (immutability, retention hold), storage
├── containercheckpoint/archive/         # NEW: archive subresource (streams from registry, D11)
├── checkpointstore/                     # NEW
├── clustercheckpointstore/              # NEW: default-uniqueness check (FR-013)
└── rest/storage_checkpoint.go           # NEW: group storage wiring

plugin/pkg/admission/checkpoint/policy/  # NEW: create-time Pod checks (running, container,
                                         #   opt-out, store scope)
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/  # MODIFIED: view/edit/admin aggregation,
                                         #   checkpoint-security-responder role
plugin/pkg/auth/authorizer/node/        # MODIFIED: S3 scoped Secret read for store credentials

pkg/features/kube_features.go            # MODIFIED: ContainerCheckpointAPI (alpha 1.38, false)

pkg/controller/checkpointstore/          # NEW: probe controller (D6)
pkg/controller/checkpoint/               # NEW: lifecycle controller (D7): queue, import, TTL,
                                         #   node loss, deletion
cmd/kube-controller-manager/app/controllermanager.go  # MODIFIED: register both controllers
cmd/kube-controller-manager/names/controller_names.go # MODIFIED: controller names

pkg/kubelet/checkpoint/                  # NEW: capture.go, transfer.go (OCI client), cache.go
                                         #   (digest cache with singleflight), restore.go
pkg/kubelet/container/runtime.go         # MODIFIED: CheckpointPod and RestorePod on Runtime
pkg/kubelet/kuberuntime/kuberuntime_manager.go  # MODIFIED: restore branch in SyncPod
pkg/kubelet/kubelet_pods.go (or equivalent status reason file)  # MODIFIED: CheckpointNotReady reason
pkg/kubelet/server/server.go             # UNCHANGED behavior: node endpoint shares capture helper
pkg/kubelet/metrics/                     # MODIFIED: new kubelet metrics (operations.md)

pkg/controller/... and pkg/kubelet/...   # Metrics registered through existing component metrics

vendor/ and go.mod, go.sum               # MODIFIED: one pinned OCI client (generated)

test/integration/checkpoint/             # NEW: API-level scenarios with an in-process registry
test/e2e_node/checkpoint_restore.go      # NEW: capture and restore on containerd
test/e2e_node/checkpoint_container.go    # EXISTING: node endpoint regression, unchanged
test/e2e/checkpoint/                     # NEW: [Feature:ContainerCheckpointAPI] cluster e2e
cluster/gce/gci/configure-helper.sh      # MODIFIED: audit policy rules
cluster/gce/gci/audit_policy_test.go     # MODIFIED: audit coverage test
```

**Structure Decision**: Split by Kubernetes component (API, control plane, node, CLI), following the in-tree layout. The public contract lives in `staging/`, server and node behavior in `pkg/`, and tests in `test/`. Node capture and restore live in a new `pkg/kubelet/checkpoint` package, not in `pkg/kubelet/server`, so that the existing endpoint stays unchanged (SC-010). Lifecycle and probing live in two KCM controllers, so each has one owner and one work queue.

## Delivery Phases

Each phase is one or more reviewable PRs, each passing `make verify`. Tasks in `tasks.md` (created in the next step) are derived from these phases.

| Phase | Scope | Exit criteria | Spec coverage |
|-------|-------|---------------|---------------|
| P0: Spikes | S1 (containerd `CheckpointPod`, `RestorePod`, sidecars, leave-running), S2 (OCI client choice), S3 (NodeAuthorizer rule) | Written results in research.md, with any design change applied to D4, D5, or D9 | Blocks all later phases |
| P1: API and gate | `checkpoint.k8s.io/v1alpha1` types, `Container.restoreFrom`, validation, gate, generated code, registry storage, RBAC roles, audit policy | `make update` clean, API integration test for create, validation, immutability, retention hold, default-store uniqueness | FR-012, FR-013, FR-025, FR-037 to FR-042, FR-046 |
| P2: Stores and probes | `CheckpointStore` and `ClusterCheckpointStore`, probe controller, status reasons, probe interval config | Integration test: wrong credentials give `AuthFailed` with URL and status in 60s; fixed Secret recovers within one interval; redirects followed; unreachable host within 10s | FR-014 to FR-020, FR-043, SC-005, SC-006 |
| P3: Capture | Kubelet `CheckpointPod` path, staging, push via OCI client, status updates, opt-out re-check, `Migration` stop, cancellation, size limit, events and metrics | Node e2e capture to `Completed` with digest match; process identity unchanged; `PolicyNever` writes nothing; oversize refused before upload | FR-001 to FR-008, FR-044, FR-045, SC-001, SC-004 |
| P4: Lifecycle and retention | Lifecycle controller: queue and serialization, `NodeLost`, TTL, forensic retention and hold, archive deletion finalizer, import | Integration: second capture waits in `Pending`; deletion held during retention; archive deletion failure keeps object with message; import reaches `Completed` or `Failed` with reason | FR-006, FR-009 to FR-011, FR-021 to FR-024, FR-026 |
| P5: Restore | Kubelet restore branch, `CheckpointNotReady`, digest cache, `RestorePod`, security-context diff event, `RestoreFailed` | Node e2e: restore from a checkpoint in another namespace; no cold start on failure; cache hit on second Pod; settings-differ event | FR-027 to FR-034, SC-002, SC-003 |
| P6: Download and CLI | Archive subresource streaming, `kubectl checkpoint download` and `verify` | Digest-verified download passes; tampered file fails | FR-035, FR-036, SC-008 |
| P7: Migration hook for Jobs | Job controller opt-in to migration-on-reclaim | Spec User Story 5 scenarios; opt-out Pods fall back to eviction | Story 5 (controller side is out of scope of this plan's core; see Complexity Tracking) |

Note on P7: The spec places Job preemption under User Story 5. Its implementation is a Job-controller change in `pkg/controller/job`, which this plan records but does not design in detail. It becomes its own task group after P5 is stable.

## Complexity Tracking

> Fill ONLY if Constitution Check has violations that must be justified

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New in-tree API group (`checkpoint.k8s.io`) with three kinds | Spec requires a namespaced object with status, a cluster-scoped default store, and a `restoreFrom` field on Pod containers. Only in-tree APIs can add the Pod field and kubelet behavior with gating. | A CRD cannot add a typed field to core `Container`, cannot make the kubelet honor it, and cannot use the `ContainerCheckpointAPI` gate for the Pod field. |
| New kubelet responsibility: OCI registry push and pull, with credentials | Archives are produced on the node, and the runtime cannot push to registries (D5). | Control-plane transfer needs a new node-to-control-plane data path. A sidecar agent is a new deployable the spec does not describe. |
| NodeAuthorizer grants the node read on store Secrets scoped to assigned checkpoints | The kubelet must authenticate to a namespace store to push or pull (D5). | Shipping credentials to nodes permanently widens node secret access. Scoping to assigned checkpoints and Pods limits it. Needs sig-node and sig-auth review (SC-009 scope). |
| Two new kube-controller-manager controllers | Probing is a periodic, control-plane-reachable job (D6). Lifecycle needs one writer for queueing, TTL, and node-lost decisions (D7). | Probing in the API server adds I/O to the request path. Lifecycle in the registry cannot run long operations. Merging both into one controller muddles two work queues with different intervals. |
| New vendored dependency (OCI registry client) | No registry client is in the tree (research.md Repository facts). | Writing a registry client from scratch is larger and riskier than pinning a maintained library. The pin is one `go.mod` change via `hack/pin-dependency.sh`. |
| Kubelet restore branch in `SyncPod` that creates sandboxes through `RestorePod` | The CRI restore is pod-sandbox-level (`RestorePod`), and the kubelet must choose it when a container names a checkpoint. | Adding a container-level restore RPC changes the CRI contract. Both paths would need maintenance during alpha. |

## Open Items and Review Gates

| Item | Owner | Gate |
|------|-------|------|
| Cross-namespace restore read risk (D10) | sig-auth | Before beta. Alpha ships per PRD. |
| Node read of store Secrets (D5, S3) | sig-node, sig-auth | Before P5 merges. |
| Migration captures versus opt-out conflict (spec Assumptions) | sig-node, payments partner | Before P3 merges. Plan assumes opt-out wins. |
| Opt-out is a plain annotation, editable by Pod editors (spec Assumptions) | Compliance (QSA) | Before the feature is relied on for QSA scope. |
| Scale assumption (10k checkpoints, 500 stores) | sig-scalability | Before beta. |
| Runtime support (containerd 2.x `CheckpointPod`, `RestorePod`) | Spike S1 | Blocks P3 and P5. |
| Registry client selection (S2) | Plan owner | Blocks P2. |
| Constitution file is a template (D1) | Project maintainers | Not blocking. Run `/speckit-constitution` when ready. |
