# Implementation Plan: Container Checkpoint & Restore API

**Branch**: `001-container-checkpoint-restore` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-container-checkpoint-restore/spec.md`

## Summary

Turn the kubelet's node-local checkpoint endpoint into a namespaced API. Three new alpha kinds in a new API group `checkpoint.k8s.io/v1alpha1` (`ContainerCheckpoint`, `CheckpointStore`, `ClusterCheckpointStore`), a new `restoreFrom` field on `core/v1 Container`, a kube-controller-manager controller (store probing, TTL, forensic hold, archive deletion), a kubelet checkpoint manager (capture, upload, node cache, restore), an `archive` streaming subresource served by the kube-apiserver for download, admission plugins (opt-out policy, cross-namespace restore authorization, hold protection), RBAC role changes, and `kubectl checkpoint` commands. Everything sits behind one new alpha gate, `ContainerCheckpointRestore` (v1.39), which depends on the existing `ContainerCheckpoint` gate. The existing `/checkpoint` kubelet endpoint is untouched (FR-024).

Key design decisions (details in [research.md](research.md)):

- New API group instead of `lifecycle.k8s.io`: different ownership and RBAC surface; follows the `pkg/apis/<group>` + `staging/src/k8s.io/api/<group>/v1alpha1` pattern.
- Node assignment through `spec.source.pod` → `status.nodeName` set by the controller; kubelet watches by field `status.nodeName` and the node authorizer/NodeRestriction limit it to its own objects (FR-023).
- Restore uses CRI `CreateContainer` with the local archive as the image reference (the mechanism containerd and CRI-O already support); no new CRI RPC.
- Cross-namespace restore authorization is a SubjectAccessReview-style check in admission for a new virtual verb `restore` on `containercheckpoints` in the checkpoint's namespace, evaluated against the request user (default-deny).
- Registry I/O goes through OCI distribution client code in a shared internal package with an SSRF-safe dialer (FR-012).

## Technical Context

**Language/Version**: Go (version pinned by the repo's `.go-version`/go.mod; no change)

**Primary Dependencies**: existing in-tree `k8s.io/apiserver` registry/strategy/admission frameworks, `k8s.io/client-go` informers, CRI (`k8s.io/cri-api`), kubectl `cmd/util`/`genericclioptions`; registry access via OCI distribution HTTP API using `net/http` plus the standard bearer-token flow. A third-party OCI library is only added through `hack/pin-dependency.sh` + `hack/update-vendor.sh` if the in-tree HTTP client proves insufficient (see research R5).

**Storage**: etcd for the three kinds (new storage-factory resources); archives live in an OCI registry; node-local cache and scratch under the kubelet root dir (`<root>/checkpoints`, `<root>/checkpoint-cache`), digest-addressed, LRU-bounded.

**Testing**: Go unit tests (strategy, validation, controller, kubelet manager, admission, authorizer graph), API roundtrip/fuzz tests via the existing `testing` helpers, `test/integration` (apiserver, admission, RBAC, controller with a fake in-process registry), `test/e2e_node` (capture/restore with a real runtime, serial, feature-tagged), kubectl command tests. `make test WHAT=...`, `make test-integration WHAT=...`.

**Target Platform**: Linux nodes with containerd ≥ 2.0 or CRI-O ≥ 1.25 with CRIU; control plane is platform-neutral.

**Project Type**: Kubernetes core (apiserver + controller-manager + kubelet + kubectl + staging API modules).

**Performance Goals**: SC-003 warm restore <30s with a cached 3 GiB archive; SC-002 <10 min forensic capture for 4 GiB; store status within 2 min (SC-006); archive cleanup within 5 min (SC-009). Streaming only; no in-memory buffering of archives.

**Constraints**: Alpha, off by default; with the gate off no API served, no field accepted, no behavior change (FR-033, SC-011). Max archive size default 64 GiB; probe timeout 10s; response body excerpt ≤1 KiB. Generated files only via `make update`.

**Scale/Scope**: Per-node serialized captures per container (FR-006); controllers scale like other core controllers (one worker pool, informers on checkpoints, stores, pods).

No NEEDS CLARIFICATION remain; the planning decisions the spec deferred (FR-015 mechanism, node assignment, restore mechanism) are resolved in research.md.

## Constitution Check

`.specify/memory/constitution.md` is the unfilled template, so it defines no ratified principles. The binding project rules are taken from `AGENTS.md` and used as the gates:

| Gate | Status |
|------|--------|
| Generated files (`zz_generated.*`, `generated.pb.go`, `generated.proto`, openapi, docs) never hand-edited; produced by `make update` | Pass: tasks must run `make update`, not edit |
| `go.mod`/`go.work` untouched except via `hack/pin-dependency.sh` + `hack/update-vendor.sh`; no `go mod tidy` | Pass: no new dependency planned |
| Staging is source of truth; staging never imports `k8s.io/kubernetes` | Pass: API types in `staging/src/k8s.io/api/checkpoint`, kubectl in staging, internals in `pkg/` |
| Boilerplate header on every new `.go` file | Pass: task checklist item |
| Focused, reviewable changes; non-trivial tests only | Pass: delivered in independent slices per user story (see Phasing) |
| Feature gate + KEP-style alpha rollout | Pass: single gate `ContainerCheckpointRestore`, depends on `ContainerCheckpoint` |
| Security-sensitive defaults (default-deny, no secret exposure) | Pass: see FR-012/015/017/021 design in research.md |

Result: no violations; Complexity Tracking not needed. Re-evaluated after Phase 1: still passes. The new API group and the extra admission plugins are inherent to the feature, not optional complexity.

## Project Structure

### Documentation (this feature)

```text
specs/001-container-checkpoint-restore/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── checkpoint.k8s.io-v1alpha1.md   # REST API, subresource, admission & authz contract
│   ├── kubelet-cri-restore.md          # node-side capture/restore/cache contract
│   └── kubectl-checkpoint.md           # CLI contract
├── checklists/requirements.md
└── tasks.md                            # created by /speckit-tasks
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/checkpoint/v1alpha1/          # types, register, generated (make update)
staging/src/k8s.io/api/core/v1/types.go              # Container.restoreFrom (+ generated)
staging/src/k8s.io/client-go/{informers,listers,kubernetes}/...   # generated
staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/       # `kubectl checkpoint`, `checkpoint download`
staging/src/k8s.io/kubectl/pkg/polymorphichelpers/   # (only if shared helpers needed)
pkg/apis/checkpoint/{,v1alpha1,validation,install}/  # internal types, defaults, validation
pkg/apis/core/{types.go,validation,v1}               # internal Container.RestoreFrom, validation, conversion
pkg/registry/checkpoint/{containercheckpoint,checkpointstore,clustercheckpointstore}/  # strategy + storage (+ archive subresource REST)
pkg/registry/rbac/... / pkg/controlplane/instance.go # register REST storage provider
pkg/kubeapiserver/default_storage_factory_builder.go # storage mapping
pkg/features/kube_features.go                        # ContainerCheckpointRestore
plugin/pkg/admission/checkpointpolicy/               # restore authorization + restoreFrom gate-drop checks
plugin/pkg/admission/checkpointhold/                 # forensic hold + immutability guards (or validation in strategy; see R8)
plugin/pkg/auth/authorizer/node/                     # graph edges: node->checkpoint, pod->checkpoint->store->secret
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/     # view/edit/admin aggregation, checkpoint-responder, controller roles
pkg/controller/checkpoint/                           # store prober, TTL, hold release, archive GC, node assignment
pkg/controller/job/                                  # opt-in preemption hook (FR-032)
pkg/kubelet/checkpoint/                              # capture manager, uploader, node cache, restore preparation, settings comparison
pkg/kubelet/{kubelet.go,kuberuntime/}                # wire-in, CreateContainer restore path, CheckpointNotReady/RestoreFailed
pkg/kubelet/config/ / pkg/kubelet/apis/config        # disableRestore + cache size options (generated conversions via make update)
pkg/util/registryclient/                             # OCI registry client, token flow, redaction, SSRF-safe dialer
cmd/kube-controller-manager/app/                     # controller registration, options
cmd/kube-apiserver/app/options/                      # new options: probe interval etc. live on KCM; max size on kubelet/KCM
test/integration/checkpoint/                         # API, admission, RBAC, controller tests
test/e2e_node/                                       # capture/restore/forensic/import
test/featuregates_linter/test_data/versioned_feature_list.yaml  # updated by tooling
api/api-rules/, api/openapi-spec/, docs               # generated
```

**Structure Decision**: Follow the repo's existing per-group layout (internal types in `pkg/apis`, wire types in `staging/src/k8s.io/api`, REST in `pkg/registry`, controller in `pkg/controller`, node logic in `pkg/kubelet`, CLI in `staging/src/k8s.io/kubectl`). Shared registry client lives in `pkg/util/registryclient` so the controller (probe, delete, import manifest read), the apiserver (download) and the kubelet (upload/pull) share one SSRF-safe implementation.

### Phasing (maps to spec priorities)

1. **Foundations**: gate, API group, types, validation, storage, RBAC, node authorizer. (all stories)
2. **US1 + US5**: stores + prober, controller node assignment, kubelet capture/upload, per-container serialization, size limits, cleanup.
3. **US3**: opt-out policy at capture time (kubelet re-reads live Pod) plus controller pre-check.
4. **US2**: `restoreFrom`, admission authorization, kubelet restore, settings comparison.
5. **US4**: forensic hold, retention, responder role, migration authorization.
6. **US6/US7**: import, archive subresource, `kubectl checkpoint download`.
7. **US8**: Job preemption hook.
8. Metrics, events, audit configuration, docs, e2e.

## Complexity Tracking

No constitution violations. Not applicable.
