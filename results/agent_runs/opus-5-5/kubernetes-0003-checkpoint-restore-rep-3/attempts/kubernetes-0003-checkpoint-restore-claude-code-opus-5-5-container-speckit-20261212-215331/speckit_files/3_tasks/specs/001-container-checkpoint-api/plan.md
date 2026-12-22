# Implementation Plan: Container Checkpoint & Restore API

**Branch**: `001-container-checkpoint-api` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-container-checkpoint-api/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Turn the kubelet's node-local `nodes/checkpoint` endpoint into a namespaced Kubernetes API, Alpha in v1.39 behind
`ContainerCheckpointAPI` (requires `ContainerCheckpoint`). A new built-in group `checkpoint.k8s.io/v1alpha1` adds
`ContainerCheckpoint`, `CheckpointStore`, `ClusterCheckpointStore` and `CheckpointShare`; `core/v1 Container` gains
`restoreFrom`.

Technical approach (details in [research.md](./research.md)):

- **Capture**: a kube-controller-manager `checkpoint-controller` validates the request, serializes per container and
  assigns it to the Pod's node (`status.nodeName`). The kubelet reuses the existing CRI `CheckpointContainer` path
  into a separate kubelet-owned directory, re-checks the `Never` policy just before the CRI call, wraps the tar as a
  single-layer OCI checkpoint image and pushes it with a small in-tree OCI registry client. No CRI changes.
- **Restore**: the kubelet reads the referenced checkpoint (node-authorizer-gated; cross-namespace needs a
  `CheckpointShare`), inspects `spec.dump` from the archive, refuses with `RestoreSettingsExceedPod` if recorded
  settings exceed what it would generate for the container, then `PullImage` + `CreateContainer` from the checkpoint
  image — the restore path CRI-O and containerd already support.
- **Security**: purposes are authorized through a virtual `containercheckpointpurposes` resource (verbs `capture`,
  `download`) enforced by a new `ContainerCheckpoint` admission plugin and the `archive` subresource; forensic objects
  are held by an admission-protected finalizer with extend-only retention; every store request (control plane and
  kubelet) uses a dial-time egress guard against loopback/link-local/operator-denied destinations.
- **Download**: `containercheckpoints/archive` streams from the store through the API server; `kubectl checkpoint
  download` verifies the digest.
- **Migration**: the Job controller captures opted-in Jobs on `EvictionRequest` or configured termination taints, and
  sets `restoreFrom` on the replacement only once the checkpoint is `Completed`.

## Technical Context

**Language/Version**: Go 1.27 (`go.mod`: `go 1.27.0`), Protocol Buffers for API types (generated)

**Primary Dependencies**: k8s.io/apimachinery, apiserver, client-go, component-base (metrics, featuregate),
cri-api / cri-client (existing `CheckpointContainer`, `PullImage`, `CreateContainer`), kubectl/cli-runtime;
`github.com/opencontainers/image-spec` (already in `go.mod`, made direct via `hack/pin-dependency.sh`),
`github.com/distribution/reference` (already direct). No new third-party modules (research R5).

**Storage**: etcd for API objects (standard registry storage); OCI registries for archives (operator- or
team-owned); runtime image store as the per-node archive cache; transient kubelet-owned directory
`<root-dir>/checkpoint-api/` during capture.

**Testing**: `go test` via `make test` (unit), `make test-integration` (`test/integration/checkpoint/`),
`test/e2e_node` (CRIU-capable runtime) and `test/e2e` with `[Feature:ContainerCheckpointAPI]`, `make verify`.

**Target Platform**: Linux nodes with CRI-O ≥ 1.25 or containerd ≥ 2.0 plus CRIU; control plane on Linux. Windows
nodes: capture/restore report `RuntimeUnsupported`.

**Project Type**: Distributed system / platform (API server, controllers, node agent, CLI) — Kubernetes monorepo.

**Performance Goals**: Store `Ready` reported ≤ 60 s after creation (10 s probe timeout); capture + upload of a
3 GiB archive < 2 min plus transfer (SC-001); forensic preserve < 5 min median (SC-002); restore readiness ≤ 30 s for a
cached 3 GiB archive (SC-003). API server download must stream (constant memory per request, no buffering).

**Constraints**: Alpha, off by default; no CRI changes (FR-010); existing `nodes/checkpoint` unchanged (FR-039);
archives are Secret-equivalent (never logged, never cached in control plane); SSRF-safe egress on every hop
(FR-015); generated code only via `make update`; dependency changes only via `hack/pin-dependency.sh` +
`hack/update-vendor.sh`; staging must not import `k8s.io/kubernetes`.

**Scale/Scope**: Per-node at most one in-flight capture per container, archive ≤ 64 GiB default; store probes O(stores)
every 60 s; node-authorizer graph grows by checkpoints referenced by Pods/assigned to nodes (bounded by Pods). Code
scope: 1 new API group (4 kinds), 1 core field, 1 admission plugin, 2 controllers + Job controller changes, kubelet
package, node authorizer/NodeRestriction changes, kubectl command, RBAC.

All Technical Context items are resolved; no NEEDS CLARIFICATION remain (see [research.md](./research.md) R1–R21).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template, so the gates are the project rules in `AGENTS.md` plus
Kubernetes API/KEP process requirements (research R21).

| # | Gate (source) | Pre-research | Post-design | Evidence |
|---|---|---|---|---|
| G1 | Generated files never hand-edited; run `make update` (AGENTS.md) | PASS | PASS | Types in `staging/src/k8s.io/api/checkpoint/v1alpha1`; deepcopy, conversion, defaults, protobuf, OpenAPI, clients, applyconfigs, declarative validation generated. |
| G2 | `go.mod`/vendor only via `hack/pin-dependency.sh` + `hack/update-vendor.sh`; no `go mod tidy` (AGENTS.md) | PASS | PASS | Only `opencontainers/image-spec` moves indirect→direct; no new modules (R5). |
| G3 | Staging is source of truth; staging never imports `k8s.io/kubernetes` (AGENTS.md) | PASS | PASS | External types and kubectl in staging; registry client, egress guard, controllers, kubelet code in `pkg/` (only used by k/k binaries). kubectl needs no registry client. |
| G4 | Boilerplate header on every `.go` file (AGENTS.md) | PASS | PASS | Checked by `make verify` (`verify-boilerplate`). |
| G5 | Focused, reviewable changes (AGENTS.md) | PASS | PASS | Delivered as independent PR series aligned with spec priorities (see Delivery slices). |
| G6 | Meaningful tests, no trivial coverage tests (AGENTS.md) | PASS | PASS | Tests target security invariants (R20): RBAC matrix, forensic tamper, SSRF, privilege ceiling, `Never`. |
| G7 | Comments explain why; actionable, specific error messages (AGENTS.md) | PASS | PASS | Error contract in [contracts/rest-and-admission.md](./contracts/rest-and-admission.md) names field, value and remedy. |
| G8 | New API behind alpha feature gate, off by default; KEP/PRR update (k8s process) | PASS | PASS | `ContainerCheckpointAPI` Alpha 1.39, depends on `ContainerCheckpoint`; group disabled in default `--runtime-config`. |
| G9 | API conventions: spec/status, conditions, union, immutability, field selectors (k8s process) | PASS | PASS | [data-model.md](./data-model.md); API review items flagged in research (R11, R16). |
| G10 | Existing behaviour unchanged when gate off; `nodes/checkpoint` unchanged (spec FR-039) | PASS | PASS | Refactor keeps endpoint path/dir/file name; `restoreFrom` dropped when disabled. |

No violations; Complexity Tracking documents deliberate scope choices only.

## Project Structure

### Documentation (this feature)

```text
specs/001-container-checkpoint-api/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── checkpoint-v1alpha1-types.md
│   ├── rest-and-admission.md
│   ├── rbac.md
│   ├── kubectl-checkpoint.md
│   └── node-and-registry.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
# API types (staging = source of truth)
staging/src/k8s.io/api/checkpoint/v1alpha1/        # doc.go, register.go, types.go (+ generated)
staging/src/k8s.io/api/core/v1/types.go            # Container.RestoreFrom, ContainerRestoreSource
staging/src/k8s.io/client-go/{kubernetes,informers,listers,applyconfigurations}/checkpoint/v1alpha1/  # generated
staging/src/k8s.io/api/testdata/HEAD/checkpoint.k8s.io.v1alpha1.*  # round-trip fixtures (generated)

# Internal API
pkg/apis/checkpoint/{doc.go,register.go,types.go}
pkg/apis/checkpoint/install/
pkg/apis/checkpoint/v1alpha1/{defaults.go,register.go}
pkg/apis/checkpoint/validation/validation.go
pkg/apis/core/{types.go,validation/validation.go}  # restoreFrom
pkg/api/pod/util.go                                # dropDisabledFields for restoreFrom
pkg/features/kube_features.go                      # ContainerCheckpointAPI + dependency

# API server
pkg/registry/checkpoint/rest/storage_checkpoint.go
pkg/registry/checkpoint/containercheckpoint/{strategy.go,storage/storage.go,archive.go}  # archive = streaming subresource
pkg/registry/checkpoint/checkpointstore/{strategy.go,storage/storage.go}
pkg/registry/checkpoint/clustercheckpointstore/{strategy.go,storage/storage.go}
pkg/registry/checkpoint/checkpointshare/{strategy.go,storage/storage.go}
pkg/controlplane/instance.go, pkg/controlplane/apiserver/{apis.go,aggregator.go}
pkg/kubeapiserver/options/plugins.go               # register admission plugin
pkg/printers/internalversion/printers.go           # table columns
plugin/pkg/admission/checkpoint/                   # ContainerCheckpoint admission plugin
plugin/pkg/admission/noderestriction/admission.go
plugin/pkg/auth/authorizer/node/{graph.go,graph_populator.go,node_authorizer.go}
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/{policy.go,controller_policy.go,testdata/}

# Shared node/control-plane libraries (k/k only)
pkg/checkpoint/egress/                              # dial-time destination guard, redirect policy, excerpt sanitizer
pkg/checkpoint/registry/                            # minimal OCI distribution client (push, probe, stream, delete)
pkg/checkpoint/archive/                             # OCI checkpoint-image layout, config.dump/spec.dump reader

# Controllers
pkg/controller/checkpoint/capture/                  # checkpoint-controller
pkg/controller/checkpoint/store/                    # checkpoint-store-controller
pkg/controller/checkpoint/config/                   # component config + flags
pkg/controller/job/                                 # migration-on-preemption path
cmd/kube-controller-manager/app/{checkpoint.go,controller_descriptor.go}
cmd/kube-controller-manager/names/                  # controller names

# Kubelet
pkg/kubelet/checkpoint/                             # capture worker, archive cache GC
pkg/kubelet/checkpoint/restorepolicy/               # pure privilege-ceiling comparison
pkg/kubelet/kubelet.go                              # CheckpointContainer location refactor; wire worker
pkg/kubelet/kuberuntime/kuberuntime_container.go    # restore hook in startContainer
pkg/kubelet/server/server.go                        # unchanged behaviour; adapt call site only
pkg/kubelet/apis/config/ + staging/src/k8s.io/kubelet/config/v1beta1/  # max archive size, egress CIDRs
pkg/kubelet/metrics/

# kubectl
staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/      # checkpoint, download, import
staging/src/k8s.io/kubectl/pkg/cmd/{alpha.go,cmd.go}
staging/src/k8s.io/kubectl/pkg/cmd/util/helpers.go  # KUBECTL_CONTAINER_CHECKPOINT gate

# Tests
test/integration/checkpoint/
test/e2e_node/checkpoint_api_test.go
test/e2e/node/checkpoint_api.go
test/compatibility_lifecycle/reference/versioned_feature_list.yaml  # gate registration (regenerated)
```

**Structure Decision**: Kubernetes monorepo layout. External types and kubectl live in staging; everything used
only by k/k binaries (registry client, egress guard, controllers, kubelet logic, admission, authorizers) lives under
`pkg/` and `plugin/`. The layout mirrors existing alpha groups (`storagemigration.k8s.io`, `coordination.k8s.io/
v1alpha2`) and existing controllers (`evictionrequest`).

## Delivery slices (for `/speckit-tasks`)

Ordered to match spec priorities and the PRD dates; each slice is an independently reviewable PR set.

1. **Foundation** — gate, API group types/validation/registry (no subresource yet), RBAC aggregation, admission
   plugin skeleton (purposes, store uniqueness), node authorizer vertices for capture assignment, egress guard,
   registry client. *(Stories 1–3 prerequisites)*
2. **Capture + default store + download (P1)** — checkpoint-controller capture path, kubelet worker, `Never`
   policy, archive subresource, `kubectl checkpoint` + `download`. *(Stories 1, 2)*
3. **Namespace stores + diagnostics (P2)** — checkpoint-store-controller, `CheckpointStore`, credentials scoping in
   the graph. *(Story 3)*
4. **Restore + privilege ceiling + shares (P2)** — `restoreFrom`, kubelet restore path, `restorepolicy`,
   `CheckpointShare`, cross-namespace graph edges, archive cache GC. *(Stories 4, 5 — must ship together)*
5. **Forensics + lifecycle (P2)** — forensic store, hold finalizer, extend-only retention, refcounted deletion,
   TTL. *(Story 6)*
6. **Import (P3)** — import validation/verification, `kubectl checkpoint import`. *(Story 8)*
7. **Job migration (P3)** — Job controller path, `Migration` stop-after-upload. *(Story 7)*
8. **e2e, metrics, docs/KEP** — throughout, finalized before code freeze.

## Post-Design Constitution Re-check

Re-evaluated after writing [data-model.md](./data-model.md), [contracts/](./contracts/) and
[quickstart.md](./quickstart.md): all gates G1–G10 still PASS. The design adds no new third-party module, keeps
registry/egress code out of staging, and every spec FR maps to a component:

| FR range | Component |
|---|---|
| FR-001–007 | checkpoint-controller, kubelet capture worker, Job controller |
| FR-008–010 | admission plugin (prefix), checkpoint-controller (verification), archive reader |
| FR-011–017 | store types, checkpoint-store-controller, egress guard, node authorizer |
| FR-018–026 | `restoreFrom`, kubelet restore path, `restorepolicy`, `CheckpointShare`, node authorizer |
| FR-027–033 | admission plugin, checkpoint-controller (hold, TTL, refcounted deletion) |
| FR-034–035 | archive subresource, kubectl download |
| FR-036–039 | bootstrap policy, node authorizer, NodeRestriction, unchanged kubelet endpoint |
| FR-040–043 | feature gate, component config, metrics, Events, audit annotations |

## Complexity Tracking

No constitution violations. Deliberate choices that add scope, recorded for reviewers:

| Choice | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| In-tree OCI registry client (`pkg/checkpoint/registry`) | Push, probe, stream and delete against OCI registries from three components | Vendoring `go-containerregistry` adds a large dependency tree and still needs wrapping for the egress guard (R5) |
| Virtual `containercheckpointpurposes` authz resource + admission plugin | RBAC cannot discriminate on `spec.purpose`; forensic isolation (FR-027, FR-037) needs it | Separate kinds per purpose duplicate the API; default VAP objects can be deleted by operators and can't express custom-verb checks cleanly (R7) |
| Dial-time egress guard used by API server, KCM and kubelet | Tenant-controlled URLs are fetched from the control plane (FR-015) | URL validation at admission is bypassed by DNS rebinding, redirects and token realms (R6) |
| Kubelet-side archive inspection before restore | Only point where archive contents and generated container config are both available (FR-022) | Admission cannot read multi-GB archives; rewriting the archive breaks CRIU restore (R11) |
| Job opt-in via annotation for Alpha | Avoids `batch/v1` API churn for an alpha experiment | A `batch/v1` field is planned for Beta after API review (R16) |
