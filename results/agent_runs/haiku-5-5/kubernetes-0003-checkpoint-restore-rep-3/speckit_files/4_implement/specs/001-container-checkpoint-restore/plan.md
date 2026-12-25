# Implementation Plan: Container Checkpoint & Restore API

**Branch**: `001-container-checkpoint-restore` (not created in this step; repo is at detached `d576041686e`) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-container-checkpoint-restore/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a namespaced API, `checkpoint.k8s.io/v1alpha1`, to take, import, store, download, and restore container checkpoints. It is gated behind a new Alpha gate, `ContainerCheckpointAPI` (default off), which requires the existing `ContainerCheckpoint` gate.

Technical approach, per [research.md](./research.md):

- **Capture** reuses the existing CRI `CheckpointContainer` call (R1). A new kubelet path reads a `ContainerCheckpoint`, captures, uploads, and records status. The node `/checkpoint` endpoint is unchanged.
- **Restore** uses CRI `RestorePod` (R2). The repo has no container-scoped restore RPC. Alpha therefore restricts `restoreFrom` to a matching set of checkpoints that cover all regular containers. This is a decision that needs sig-node sign-off.
- **Stores** are a namespaced `CheckpointStore` and a cluster-scoped `ClusterCheckpointStore`. Both are probed by a controller with an in-tree OCI Distribution client (R5). No new third-party dependency.
- **Authorization** follows the existing `edit`, `view`, and `admin` bootstrap roles, plus a new `checkpoint-responder` cluster role (R6).
- **Job migration** is a Job-controller request path for opted-in Jobs (R7).

## Technical Context

**Language/Version**: Go, version pinned in `go.mod` (`go 1.27.0`).

**Primary Dependencies**: In-tree only. `k8s.io/apimachinery`, `k8s.io/apiserver`, `k8s.io/cri-api` and `k8s.io/cri-client` (staging), `github.com/opencontainers/go-digest` (already vendored). No registry client library (R5).

**Storage**: The API object store (etcd) for `ContainerCheckpoint`, `CheckpointStore`, and `ClusterCheckpointStore`. Archives live in the OCI registry named by the store. Node-local archive cache on the kubelet, keyed by digest (FR-030).

**Testing**: `make test WHAT=<pkg>` for unit tests. `make test-integration WHAT=./test/integration/checkpoint` for API and gate behavior. `make test-e2e-node` for node capture and restore. A fake OCI registry (`httptest`) for probe and transfer tests (R5).

**Target Platform**: Linux. kube-apiserver, kube-controller-manager, and kubelet. Nodes run containerd 2.0 or later, or CRI-O 1.25 or later, with the checkpoint/restore plugin.

**Project Type**: Kubernetes core feature across API server, controller, kubelet, RBAC, and kubectl. Not a standalone library.

**Performance Goals**: Restore reaches Ready in under 30 seconds in 95% of trials for the reference workload (SC-001). Store probe at least every 60 seconds, and the probe times out after 10 seconds (FR-018, FR-019).

**Constraints**:
- Feature off means no new visible behavior and the node `/checkpoint` endpoint unchanged (FR-044, SC-010).
- Credentials never appear in status, events, or logs (FR-017).
- Forensic archives are immutable and cannot be deleted before retention ends (FR-033 to FR-035).
- Archive limit 64 GiB default (FR-010).
- No new `go.mod` entries. `hack/pin-dependency.sh` and `hack/update-vendor.sh` are not needed for this plan.

**Scale/Scope**: Reference workloads include 40-replica restores from one checkpoint (archive fetched once per node per digest). Per-container scope. Alpha out-of-scope items (N1 to N5) are in the spec.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, with placeholder principles. There are no constitution principles to check against. The gates below come from the repository's `AGENTS.md` (Constraints and Contributor Guidelines) instead. This is recorded as a decision.

| Gate (source: AGENTS.md) | Status | Notes |
|---|---|---|
| Generated files are read-only; use `make update` (`zz_generated.*`, `generated.pb.go`) | PASS | New types regenerate deepcopy, openapi, protobuf, and clients through `make update`. No hand edits. |
| `go.mod` / `go.work` generated; no `go mod tidy` | PASS | No new dependencies (R5). If a registry library is added later, use `hack/pin-dependency.sh` and `hack/update-vendor.sh`. |
| Staging is source of truth for `k8s.io/*`; staging never imports `k8s.io/kubernetes` | PASS | New types go in `staging/src/k8s.io/api/checkpoint/v1alpha1`. Shared client types go in staging. Nothing in staging imports the main module. |
| License header on every `.go` file | PASS | Required for each new file (`hack/boilerplate/boilerplate.go.txt`). Checked by `make verify`. |
| Focused, reviewable changes; tests that are not trivial | PASS | Tests are scoped to behavior: policy refusal, store failure classes, digest checks, restore failures, gate on and off. No coverage-only tests. |
| PR disclosure of AI use; human responsibility; no `Co-authored-by` or `fixes #` in commits | DEFERRED | Applies at PR time, not in the plan. |
| Packages lowercase, one word, matching directory | PASS | Package names are single lowercase words matching their directories (`checkpoint`, `containercheckpoint`, `checkpointstore`, `clustercheckpointstore`). |
| API design review by sig-api-machinery and sig-node | PENDING | Merge gate, not an implementation task. Pending until a human approves (T104). |

**Gate result**: PASS. No unjustified violations. The two design deviations in Complexity Tracking are justified there.

## Phase 0 Output

[research.md](./research.md) resolves each unknown. Eight findings and decisions (R1 to R8). Items that need external verification (R8) become spike tasks.

## Phase 1 Output

- [data-model.md](./data-model.md): `ContainerCheckpoint`, `CheckpointStore`, `ClusterCheckpointStore`, Pod restore reference, archive, node-local cache.
- [contracts/api.md](./contracts/api.md): resources, subresources, error reasons, admission rules, RBAC, audit.
- [contracts/kubelet-cri.md](./contracts/kubelet-cri.md): capture and restore flow across kubelet and CRI, failure handling.
- [quickstart.md](./quickstart.md): validation scenarios for each user story and the gate-off regression.

### Post-design Constitution (AGENTS.md) re-check

PASS. The design adds no generated-file edits by hand, no new dependencies, and no staging-to-main imports. The contracts keep the node endpoint unchanged.

## Project Structure

### Documentation (this feature)

```text
specs/001-container-checkpoint-restore/
├── spec.md                  # Feature specification (input)
├── plan.md                  # This file (/speckit-plan output)
├── research.md              # Phase 0 output
├── data-model.md            # Phase 1 output
├── quickstart.md            # Phase 1 output
├── contracts/
│   ├── api.md               # API contract
│   └── kubelet-cri.md       # Kubelet and CRI contract
├── checklists/
│   └── requirements.md      # Existing spec checklist
└── tasks.md                 # Phase 2 output (/speckit-tasks, NOT created by /speckit-plan)
```

### Source Code (repository root)

Patterned on the `lifecycle/v1alpha1` group (`staging/src/k8s.io/api/lifecycle`, `pkg/apis/lifecycle`, `pkg/registry/lifecycle`), which is the closest existing Alpha group.

```text
staging/src/k8s.io/api/checkpoint/v1alpha1/
├── doc.go, register.go, types.go                     # hand-written types
└── zz_generated.*, generated.proto, generated.pb.go  # make update only

pkg/apis/checkpoint/
├── install/install.go
├── validation/validation.go                          # admission rules from contracts/api.md
├── register.go, types.go (internal)
└── zz_generated.deepcopy.go                          # make update only

pkg/registry/checkpoint/
├── containercheckpoint/                              # storage, status, archive subresource, finalizer for Forensic hold
├── checkpointstore/
└── clustercheckpointstore/                           # single-default rule

pkg/controller/checkpoint/
├── controller.go                                     # capture orchestration and status updates
├── store_probe.go                                    # 60-second probe, Ready conditions
├── job_migration.go                                  # Job preemption hook (opt-in Jobs)
└── registry/                                         # in-tree OCI Distribution client (R5)

pkg/kubelet/checkpoint/
├── capture.go                                        # CheckpointContainer, size check, upload, cleanup
├── restore.go                                        # RestorePod, matching set check, RestoreSettingsDiffer
└── archivecache.go                                   # node-local cache keyed by digest

pkg/kubelet/server/                                   # unchanged (FR-044)
pkg/kubelet/kuberuntime/                              # wiring only

pkg/apis/core/validation/                             # restoreFrom field validation, gate check
pkg/features/kube_features.go                         # ContainerCheckpointAPI (Alpha, default false)
pkg/kubeapiserver/default_storage_factory_builder.go  # register checkpoint.k8s.io/v1alpha1 resources
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/     # edit, view, admin aggregation; checkpoint-responder role
staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/       # capture, forensic, migration, download (FR-041)

test/integration/checkpoint/                          # API, gate on/off, RBAC, finalizer, single-default
test/e2e_node/checkpoint_test.go                      # capture and restore on a real node
```

**Structure Decision**: New API group in staging and a controller in `pkg/controller`, following `lifecycle/v1alpha1`. Node-side capture and restore live in a new `pkg/kubelet/checkpoint` package, so the existing `/checkpoint` endpoint code is untouched. The Pod field change goes into core API validation behind the gate. The registry client stays in-tree under the controller until a second consumer appears.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Pod-scoped restore rule: a Pod using `restoreFrom` must restore all regular containers from one matching checkpoint set (deviates from per-container wording in the spec) | The CRI in this tree has only `RestorePod` (pod-scoped) for restore. There is no container-scoped restore RPC (R2). | Adding a `RestoreContainer` CRI RPC means a new CRI API revision and runtime implementations in containerd and CRI-O, which is more than Alpha should carry. Using `CheckpointPod` for capture was rejected because it changes the spec's per-container capture semantics. |
| New `checkpoint.k8s.io` API group plus a new in-tree OCI client | The spec needs its own resources and status model. No registry client is vendored (R5). | Putting types in `core/v1` needs a core API review and cannot be gated as cleanly. Adding `go-containerregistry` brings a large dependency tree for Alpha. Both were rejected for Alpha, with revisit points noted in research R4 and R5. |
