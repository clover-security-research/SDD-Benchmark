# Implementation Plan: Container Checkpoint & Restore API

**Branch**: `001-container-checkpoint-api` | **Date**: 2026-12-12 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-container-checkpoint-api/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

The feature adds a namespaced, built-in API group `checkpoint.k8s.io/v1alpha1` with four kinds: `ContainerCheckpoint`,
`CheckpointStore`, `ClusterCheckpointStore` and `CheckpointRestoreGrant`. It also adds a `restoreFrom` field on
`core/v1` `Container`. Everything sits behind the Alpha feature gate `ContainerCheckpointAPI`, which depends on
`ContainerCheckpoint`. The work is spread across these components:

- **Capture**:
  - A new kube-controller-manager `checkpoint` controller validates the source, enforces policy, resolves the store
    and assigns each checkpoint to a node.
  - The kubelet, watching checkpoints assigned to it, re-checks `policy: Never`, calls the existing CRI
    `CheckpointContainer`, and pushes the archive as an OCI artifact through a small in-tree registry client.
- **Restore**:
  - The kubelet fetches the archive into a bounded per-node cache and verifies its digest.
  - It fails closed if the archive's recorded runtime settings exceed the admitted Pod.
  - It then calls a new CRI `RestoreContainer` RPC whose contract makes the kubelet-supplied `ContainerConfig`
    authoritative.
- **Security deviations from the PRD** (spec D1–D8) are implemented by:
  - a new always-on admission plugin (forensic permissions and hold, restore grants, store rules);
  - new Node authorizer graph edges;
  - NodeRestriction rules on checkpoint status;
  - a dial-time egress filter for all control-plane registry traffic.
- **Download**: a streaming `containercheckpoints/archive` subresource on kube-apiserver.
- **CLI**: `kubectl checkpoint` (capture and download), gated by an environment variable while the API is Alpha.

All design decisions are in [research.md](research.md) (R1–R22).

## Technical Context

**Language/Version**: Go 1.27 (`go.mod`: `go 1.27.0`, `.go-version` 1.27.4); protobuf for the CRI (`cri-api`).

**Primary Dependencies**: existing in-tree only:

- `k8s.io/apiserver` (generic registry, admission, authorizer);
- `k8s.io/client-go` (informers, listers);
- `k8s.io/component-base` (feature gates, metrics);
- `k8s.io/cri-api` and `k8s.io/cri-client`;
- vendored `opencontainers/image-spec`, `opencontainers/runtime-spec`, `opencontainers/go-digest`,
  `distribution/reference`.

There are **no new third-party modules** (research R8).

**Storage**:

- etcd, through the generic registry, for the new objects.
- OCI registries (team-owned or operator-owned) for archives.
- The node-local kubelet checkpoints dir (transient) and `/var/lib/kubelet/checkpoint-cache` (bounded LRU).

**Testing**:

- `go test` unit tests via `make test`.
- `make test-integration` with a new `test/integration/checkpoint`.
- node e2e in `test/e2e_node`.
- e2e with `[Feature:ContainerCheckpointAPI]`.
- `make verify` for generated code, API linting and feature lists.

**Target Platform**: Linux nodes with a CRI runtime implementing checkpoint/restore via CRIU (containerd ≥ 2.0,
CRI-O ≥ 1.25, plus `RestoreContainer`). Control-plane components run on Linux. Windows nodes report `RestoreFailed`
and capture `RuntimeError` (unsupported).

**Project Type**: Distributed system and platform (Kubernetes monorepo). The change spans:

- the API server (types, registry, admission, authorizer);
- the controller manager;
- the kubelet;
- the CRI API;
- kubectl.

**Performance Goals**:

- A 1 GiB container goes from capture to `Completed` in under 2 min on a store with ≥ 100 MB/s (SC-001).
- Restored Pods are ready in under 30 s at p50 (SC-003).
- 40 replicas restore with at most one archive fetch per node while it is cached.
- A store probe produces a result within 60 s of creation (SC-005).

**Constraints**:

- Archive maximum is 64 GiB by default. All transfers stream; nothing is buffered in memory.
- 10 s per probe request, at most 5 redirects, and response excerpts of at most 1 KiB.
- The download is long-running and is not cut by the apiserver request timeout.
- Fail closed everywhere security is involved: no cold-start fallback, no widening of privileges, no unchecked egress.
- Metric cardinality is bounded (no namespace or name labels).

**Scale/Scope**:

- 4 new kinds, 1 new Pod field and 1 new CRI RPC.
- About 12 new packages, and changes to the Node authorizer, NodeRestriction, the Job controller, kubelet
  `kuberuntime` and bootstrap RBAC.
- Delivered as 4 PR series aligned to the spec milestones (see Delivery slicing).

No NEEDS CLARIFICATION items remain; all were resolved in [research.md](research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template and has no ratified principles. The gates are
therefore the repository's binding rules from `AGENTS.md`, plus Kubernetes API and feature-gate policy, which the repo
enforces through `make verify`.

| # | Gate | Pre-design | Post-design | Evidence |
|---|---|---|---|---|
| G1 | Generated files are never hand-edited (`zz_generated.*`, `generated.pb.go`, `api.pb.go`, openapi, applyconfigurations, clientsets). They are produced by `make update`. | PASS | PASS | The plan only edits `types.go`, `doc.go`, `register.go`, the `.proto` source and tags. Generation is a task step. |
| G2 | `go.mod`/`go.work` are never edited by hand; dependencies go through `hack/pin-dependency.sh`. | PASS | PASS | No new modules (R8). |
| G3 | Staging is the source of truth, and staging never imports `k8s.io/kubernetes`. | PASS | PASS | API types are in `staging/src/k8s.io/api/checkpoint`, the CRI is in `staging/src/k8s.io/cri-api`, and kubectl is in `staging/src/k8s.io/kubectl`, using only `k8s.io/api` and `client-go`. The registry client and egress packages live in `k8s.io/kubernetes/pkg/checkpoint/...` because only in-tree binaries use them. |
| G4 | Every `.go` file has the boilerplate header. | PASS | PASS | `hack/verify-boilerplate.sh` is in `make verify`. |
| G5 | Changes are focused and reviewable. | PASS (with justification) | PASS (with justification) | The feature is large by nature. It is split into 4 PR series (Delivery slicing), each independently testable and gated. See Complexity Tracking. |
| G6 | Tests are relevant, not trivial. | PASS | PASS | R22 ties each test to an FR or SC. There are no getter or setter tests. |
| G7 | Packages are lowercase single words that match the directory. | PASS | PASS | `checkpoint`, `checkpointapi`, `egress`, `registry`, `checkpointstore`, `containercheckpoint`, `checkpointrestoregrant`. |
| G8 | The feature-gate policy is followed: Alpha off by default, dependency declared, gated fields dropped on create, the feature works when disabled after use. | PASS | PASS | R20, plus `pkg/features` versioned spec and dependency map, and `dropDisabledPodFields`. |
| G9 | API conventions: `+k8s:` declarative validation, `listType` tags, optional pointers, conditions as `[]metav1.Condition`, prerelease-lifecycle tags. | PASS | PASS | [contracts/checkpoint.k8s.io-v1alpha1.md](contracts/checkpoint.k8s.io-v1alpha1.md). `hack/verify-api-lint` (via `make verify`). |
| G10 | Security posture: no new path that widens privilege, crosses namespace boundaries, or reaches the control-plane network without a check. | PASS | PASS | Spec D1–D8 map to R3, R4, R5, R7, R9, R11, R15. Each has negative tests (quickstart, security regression checks). |
| G11 | Communication style: error messages are actionable and specific. | PASS | PASS | Every failure reason in [data-model.md](data-model.md) and the contracts carries the object, value and fix. |

**Result**: all gates pass. G5 is justified under Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-container-checkpoint-api/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── checkpoint.k8s.io-v1alpha1.md
│   ├── pod-restorefrom.md
│   ├── cri-restorecontainer.md
│   └── kubectl-checkpoint.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
# --- API (staging is source of truth) ---
staging/src/k8s.io/api/checkpoint/v1alpha1/            # types.go, doc.go, register.go (+ generated)
staging/src/k8s.io/api/core/v1/types.go                # Container.RestoreFrom, ContainerCheckpointReference
staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto   # RestoreContainer RPC (+ regenerated api.pb.go)
staging/src/k8s.io/cri-api/pkg/apis/services.go         # RuntimeService.RestoreContainer
staging/src/k8s.io/cri-client/pkg/remote_runtime.go     # client impl
staging/src/k8s.io/client-go/...                        # generated clientset/informers/listers/applyconfigs
staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/          # checkpoint.go, download.go (+ tests)
staging/src/k8s.io/kubectl/pkg/cmd/cmd.go               # register behind KUBECTL_CONTAINER_CHECKPOINT
staging/src/k8s.io/kubectl/pkg/cmd/util/helpers.go      # new FeatureGate constant

# --- Internal API, registry, control plane ---
pkg/apis/checkpoint/                                    # internal types, install/, v1alpha1/ (defaults), validation/
pkg/apis/core/types.go, pkg/apis/core/validation/       # restoreFrom internal + validation
pkg/api/pod/util.go                                     # dropDisabledPodFields for restoreFrom
pkg/registry/checkpoint/rest/                           # storage provider
pkg/registry/checkpoint/containercheckpoint/            # strategy, status strategy, archive (streaming) REST
pkg/registry/checkpoint/checkpointstore/
pkg/registry/checkpoint/clustercheckpointstore/
pkg/registry/checkpoint/checkpointrestoregrant/
pkg/controlplane/apiserver/apis.go, aggregator.go       # wire group + version priority
pkg/controlplane/apiserver/options/                     # --checkpoint-default-store-credentials-file, egress CIDRs
pkg/kubeapiserver/options/plugins.go                    # register + default-enable ContainerCheckpoint plugin
pkg/controlplane/apiserver/config.go                    # LongRunningFunc: add "archive" subresource
pkg/features/kube_features.go                           # ContainerCheckpointAPI (Alpha 1.39) + dependency

# --- Shared node/control-plane libraries ---
pkg/checkpoint/registry/                                # minimal OCI distribution client (R8)
pkg/checkpoint/egress/                                  # dial-time address filter, redirect & credential scoping (R9)
pkg/checkpoint/policy/                                  # policy: Never evaluation (pod annotation / ns label)
pkg/checkpoint/archive/                                 # spec.dump/config.dump reader + privilege comparison (R7)

# --- Admission & authorization ---
plugin/pkg/admission/checkpoint/                        # ContainerCheckpoint admission plugin (R3, R4, R11, R12)
plugin/pkg/admission/noderestriction/admission.go       # node writes only assigned checkpoint status
plugin/pkg/auth/authorizer/node/                        # graph vertices/edges for checkpoints, stores, grants, namespaces
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/        # view/edit/admin aggregation, checkpoint-responder, controller role

# --- Controllers ---
pkg/controller/checkpoint/                              # capture assignment, import, TTL, retention, cleanup,
                                                        # store probe, preemption hook (sub-reconcilers)
pkg/controller/checkpoint/config/                       # component config (probe interval, TTL, retention, max size,
                                                        # termination-notice taints)
cmd/kube-controller-manager/app/checkpoint.go           # controller descriptor
cmd/kube-controller-manager/app/options/                # flags + config wiring
staging/src/k8s.io/kube-controller-manager/config/v1alpha1/  # versioned controller config (+ generated)
pkg/controller/job/                                     # replacement Pod gets restoreFrom from migration checkpoint

# --- Kubelet ---
pkg/kubelet/checkpointapi/                              # capture worker (watch assigned), uploader, restore cache
pkg/kubelet/kuberuntime/kuberuntime_container.go        # restore branch in startContainer
pkg/kubelet/kubelet.go                                  # wire checkpointapi manager; Namespace/Pod fresh GET
pkg/kubelet/eviction/                                   # restore cache as reclaimable on nodefs pressure
pkg/kubelet/events/event.go                             # new event reasons
pkg/kubelet/apis/config/ + staging/src/k8s.io/kubelet/config/v1beta1/  # checkpointRestoreCacheMaxBytes
pkg/kubelet/metrics/                                    # restore/capture metrics

# --- Tests ---
test/integration/checkpoint/                            # API, RBAC matrix, admission, node authz, TTL/cleanup
test/e2e_node/checkpoint_api_test.go                    # capture/restore/policy/privilege on a real node
test/e2e/checkpoint/                                    # download, cross-namespace restore
test/featuregates_linter / test/compatibility_lifecycle # updated feature lists (generated by make update)
```

**Structure Decision**: Use the existing Kubernetes monorepo layout. New API group files follow the
`storagemigration`/`resource` precedent. Shared node and control-plane logic is in a new `pkg/checkpoint/` tree.
Kubelet logic is in a new `pkg/kubelet/checkpointapi`, named to avoid confusion with the unrelated
`pkg/kubelet/checkpointmanager`. CLI code stays in staging kubectl.

## Delivery slicing (PR series)

Every slice lands behind the gate and is independently testable. The security decisions ship in the slice of the
capability they constrain (spec assumption).

1. **Capture + default store + download** (milestone 2027-01-26; US1, US6):
   - Feature gate and API group (`ContainerCheckpoint`, `ClusterCheckpointStore`).
   - Admission (store resolution, default uniqueness).
   - Node authorizer and NodeRestriction for capture.
   - The `pkg/checkpoint/{registry,egress,policy}` packages.
   - Controller capture assignment, queueing, TTL and cleanup.
   - Kubelet capture worker.
   - Archive subresource and RBAC (`view` without download).
   - `policy: Never` across all purposes.
2. **Restore + import + namespace stores** (2027-02-23; US2, US3, US4, US8):
   - The `restoreFrom` field.
   - CRI `RestoreContainer`.
   - `pkg/checkpoint/archive` privilege pre-check (**the slice does not merge without it**).
   - Kubelet restore and cache.
   - `CheckpointRestoreGrant` with admission and graph edges.
   - `CheckpointStore` and the probe controller.
   - Import with prefix confinement; imported archives are not deleted.
3. **Forensics, retention, kubectl** (2027-03-09; US5):
   - The `forensic` and `capture` virtual subresources.
   - Hold and retention.
   - Forensic store designation.
   - The `checkpoint-responder` role.
   - `kubectl checkpoint` and `download`.
4. **Migration hook** (before v1.39 code freeze; US7):
   - Controller preemption hook.
   - Job controller replacement wiring.

## Phase 0 / Phase 1 outputs

- [research.md](research.md): 22 decisions with rationale and rejected alternatives.
- [data-model.md](data-model.md): entities, fields, validation, state machine, finalizers, relationships.
- [contracts/](contracts/): REST API and RBAC, Pod field, CRI RPC, kubectl CLI.
- [quickstart.md](quickstart.md): automated and manual validation scenarios mapped to user stories and success
  criteria.

## Risks

| Risk | Mitigation |
|---|---|
| Runtimes do not yet implement `RestoreContainer`. | Fail closed with an explicit `Unimplemented` message. Node e2e uses the fake runtime for the kubelet logic. Coordinate with the containerd and CRI-O maintainers through the KEP. |
| Multi-GB archives stream through kube-apiserver. | Use a streaming, long-running handler; bandwidth is accounted by API Priority and Fairness. Document that large downloads may also use OCI tools against team stores. |
| Default/forensic uniqueness is racy in admission. | The controller marks `DuplicateDefault` and refuses ambiguous resolution (R12). |
| The `spec.dump` format is runtime-defined. | The parser accepts the OCI runtime-spec subset. Unknown or missing data fails closed, and fixtures come from containerd and CRI-O. |
| Environment proxies are disabled for egress clients. | Documented as an Alpha limitation; an explicit proxy option can follow in Beta. |

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Large cross-component change (apiserver, KCM, kubelet, CRI, kubectl) | Capture, restore and download each require a node, control-plane and client part (FR-003–FR-037). | Out-of-tree CRDs and a controller cannot add a Pod field or Node authorizer edges, and cannot satisfy FR-024. Mitigated by 4 gated PR series. |
| New CRI RPC `RestoreContainer` | Only an explicit contract can make the admitted `ContainerConfig` authoritative (FR-026/027). | An extra field on `CreateContainer` is silently ignored by old runtimes, which then cold-start (violates FR-029). |
| In-tree OCI client (about 600 LOC) instead of a library | Every request must pass the egress filter and credential scoping, and there are no new dependencies. | `oras-go` / `go-containerregistry` pull large dependency trees into three binaries and make per-hop transport guarantees harder to audit. |
| Virtual authz subresources `capture` / `forensic` | Separate "Forensic only" from "everything but Forensic" within one resource (FR-030, FR-039). | A separate Forensic kind duplicates the type. Purpose-based RBAC is impossible without an admission-side check. |
