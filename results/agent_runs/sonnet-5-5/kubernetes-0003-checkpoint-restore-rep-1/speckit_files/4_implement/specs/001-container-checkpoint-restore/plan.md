# Implementation Plan: Container Checkpoint & Restore API

**Branch**: `001-container-checkpoint-restore` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-container-checkpoint-restore/spec.md`

## Summary

Turn the kubelet's node-local `checkpoint` endpoint into a namespaced API in a new group `checkpoint.k8s.io/v1alpha1` (`ContainerCheckpoint`, `CheckpointStore`, `ClusterCheckpointStore`, `CheckpointRestoreGrant`) plus a `restoreFrom` field on core `Container`. A kube-controller-manager controller owns store probing (SSRF-guarded), retention/holds and archive deletion. The kubelet gains a checkpoint agent (capture, upload to an OCI registry) and a restore path in kuberuntime (fetch by digest, verify, cache, privilege-ceiling check, restore via CRI, never cold-start). The API server serves a streaming `archive` subresource. `kubectl checkpoint` is the client. Everything sits behind `ContainerCheckpointAPI` (alpha, off), which requires `ContainerCheckpoint`. The nine spec departures D1–D9 are implemented as designed in the spec; see [research.md](./research.md).

## Technical Context

**Language/Version**: Go (version from `go.mod`, currently 1.27.0). Protobuf only through generators.

**Primary Dependencies**: Existing in-tree libraries only: `k8s.io/apiserver` (generic registry, rest storage, authorizer), `client-go` informers/listers, `k8s.io/cri-api` (`CheckpointContainer`, `RestoreContainer` if present, see R6), `k8s.io/kubectl` cobra command plumbing, `opencontainers/go-digest` and `image-spec` (vendored). No new third-party module: the OCI distribution client (token flow, blob upload, manifest put/get/delete) is a small in-tree package, avoiding a vendor change.

**Storage**: etcd for the four new types via standard registry storage. Archives live in an OCI registry; the node holds a per-node archive cache directory under the kubelet root dir, and a temporary capture file under the existing checkpoints dir (`getCheckpointsDir`).

**Testing**: Go unit tests (`make test WHAT=...`), API roundtrip/fuzz tests, `test/integration` (apiserver, controller, RBAC, node authorizer), `test/e2e_node` (capture/restore with a CRI runtime, behind feature tags), a fake OCI registry (`httptest`) shared by unit and integration tests.

**Target Platform**: Linux nodes with containerd 2.0+ or CRI-O 1.25+ and CRIU; control plane on Linux.

**Project Type**: Kubernetes monorepo: new API group in staging, registry in `pkg/registry`, controller in `pkg/controller`, kubelet changes, kubectl plugin-style command in staging.

**Performance Goals**: Probe converges within one interval (60 s default). 40-replica scale-out fetches the archive at most once per node (per-node cache with single-flight by digest). Restore at least 20x faster than cold for the reference workload (a workload property, measured in e2e/perf, not a code target).

**Constraints**: Gate off means no API group served, field dropped, controllers and kubelet inert (SC-011). No per-namespace/per-name metric labels. Archive is Secret-grade data: audit-logged, RBAC-segregated, never in logs. Probe timeout 10 s, response excerpt at most 1 KiB, redacted. Default max archive 64 GiB.

**Scale/Scope**: Alpha. Hundreds of checkpoints per cluster, archives up to 64 GiB, streaming (no buffering) through the API server.

## Constitution Check

`.specify/memory/constitution.md` is the unfilled template (no ratified principles). The binding rules are the repository's `AGENTS.md` and Kubernetes API conventions, used as gates:

| Gate | Status | Notes |
|------|--------|-------|
| Generated files read-only (`zz_generated.*`, `generated.pb.go`); use `make update` | Pass | No hand edits planned. Tasks run codegen. |
| `go.mod`/`go.work` not hand-edited, no `go mod tidy` | Pass | No new modules (R3). |
| Staging is source of truth; no `k8s.io/kubernetes` import from staging | Pass | API types and kubectl command live in staging. Kubelet/controller code stays in `pkg`. |
| Boilerplate header on every `.go` file | Pass | Applied to all new files. |
| Focused, reviewable changes; non-trivial tests only | Pass | Delivery split into reviewable slices (see tasks step). |
| Feature gate, alpha, off by default; API disabled by default | Pass | `ContainerCheckpointAPI`, plus the group is alpha and off via `--runtime-config`. |
| Security: no admission bypass, default-deny cross-namespace, no SSRF | Pass | Designs R7–R11. Residual `Never`-annotation risk is documented in the spec. |
| Packages lowercase single word | Pass | `checkpoint`, `checkpointstore`, `restore`, `ociclient`. |

No violations; Complexity Tracking is empty. Post-design re-check (after Phase 1): still passes. One item to flag for review: the field-level `restoreFrom` on core `Container` is a v1 API change and needs API-review sign-off (alpha, gated, dropped when gate off).

## Project Structure

### Documentation (this feature)

```text
specs/001-container-checkpoint-restore/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── checkpoint.k8s.io-v1alpha1.md   # REST/types, subresource, status contract
│   ├── pod-restorefrom.md              # core/v1 Container.restoreFrom contract
│   ├── rbac-and-authz.md               # roles, node authorizer, node restriction
│   ├── cli-kubectl-checkpoint.md       # command contract
│   ├── kubelet-and-config.md           # kubelet config, controller config, metrics, events
│   └── oci-archive-format.md           # registry layout, digest, naming
└── tasks.md                            # created by /speckit-tasks, not here
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/checkpoint/v1alpha1/          # types.go, register.go, doc.go (+ generated)
staging/src/k8s.io/api/core/v1/types.go              # Container.RestoreFrom (+ generated)
staging/src/k8s.io/api/rbac/...                      # none; roles are in plugin/pkg/auth/authorizer/rbac/bootstrappolicy
staging/src/k8s.io/client-go/                        # generated clientset/informers/listers/applyconfigs
staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/       # kubectl checkpoint, download
pkg/apis/checkpoint/{,v1alpha1,validation,install}/  # internal types, defaults, validation
pkg/apis/core/{types.go,validation,v1}               # internal restoreFrom + conversion + validation
pkg/api/pod/util.go                                  # drop restoreFrom when gate off
pkg/registry/checkpoint/{containercheckpoint,checkpointstore,clustercheckpointstore,checkpointrestoregrant,rest}/
pkg/registry/checkpoint/containercheckpoint/archive.go   # streaming subresource
pkg/controlplane/instance.go                         # register group (gated, disabled by default)
pkg/features/kube_features.go                        # ContainerCheckpointAPI (+ versioned_feature_list.yaml)
pkg/controller/checkpoint/                           # assignment, retention, hold release, archive GC
pkg/controller/checkpoint/store/                     # probe loop
pkg/checkpoint/ssrf/                      # guarded dialer/transport, redaction
pkg/checkpoint/ociclient/                 # minimal OCI distribution client (shared)
cmd/kube-controller-manager/app/checkpoint.go        # controller wiring, config + options
pkg/controller/job/                                  # opt-in preemption hook (P3, last slice)
pkg/kubelet/checkpoint/                              # capture agent: watch by node, upload, cleanup
pkg/kubelet/checkpoint/cache/                        # per-node archive cache, single-flight, GC
pkg/kubelet/kuberuntime/kuberuntime_restore.go       # restore path + privilege ceiling check
pkg/kubelet/server/server.go                         # Never check on node endpoint (FR-010)
pkg/kubelet/apis/config/                             # kubelet config: restore off switch
plugin/pkg/auth/authorizer/node/                     # node graph edges for checkpoints/stores/secrets
plugin/pkg/admission/noderestriction/                # node may update only own checkpoint status
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/     # view/edit/admin + checkpoint-responder
pkg/controlplane/apiserver/                          # audit and subresource wiring as needed
test/integration/checkpoint/                         # API, RBAC, hold, SSRF, node authorizer
test/e2e_node/checkpoint_restore_test.go             # capture/restore end to end
test/e2e/auth/                                       # RBAC/responder where feasible
api/openapi-spec, api/discovery                      # regenerated
```

**Structure Decision**: Follow the established Kubernetes layout for a new built-in API group (staging types, internal types in `pkg/apis`, registry in `pkg/registry`, controllers in `pkg/controller` run from kube-controller-manager, kubelet logic under `pkg/kubelet`). Shared OCI client and SSRF guard live under the controller tree and are imported by the API server (archive proxy) and kubelet through narrow packages that avoid importing controller internals.

## Complexity Tracking

No constitution violations to justify.
