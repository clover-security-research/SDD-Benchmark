# Implementation Plan: Container Checkpoint & Restore API

**Branch**: `001-container-checkpoint-restore` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-container-checkpoint-restore/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Turn the kubelet's node-local `/checkpoint` endpoint into a namespaced API. A new built-in group `checkpoint.k8s.io/v1alpha1` adds `ContainerCheckpoint`, `CheckpointStore`, `ClusterCheckpointStore` and `CheckpointRestoreGrant`; core/v1 `Container` gains `restoreFrom`; batch/v1 `JobSpec` gains `checkpointOnEviction`. Everything sits behind `ContainerCheckpointAPI` (alpha, v1.39, off, depends on `ContainerCheckpoint`).

Technical approach (details and rejected options in [research.md](./research.md)):

- **kube-controller-manager** gets a `container-checkpoint-controller`: validates and assigns captures to nodes (one per container), registers imports from the manifest alone, probes stores, expires checkpoints, deletes archives through a finalizer, and acts as the eviction responder for Job migration.
- **kubelet** captures through the existing CRI `CheckpointContainer`, pushes the unmodified tar as a single-layer OCI artifact, and restores through a new CRI `ContainerConfig.restore` field. The container is always built from the Pod spec; the runtime must refuse an archive whose recorded settings differ, and the kubelet re-checks mounts and user before starting it.
- **kube-apiserver** serves the types, a streaming `archive` subresource with a concurrency cap, and a `ContainerCheckpoint` admission plugin for purpose authorisation and forensic holds.
- **Node authorizer + NodeRestriction** are the enforcement point for "a node sees only its own captures and the restore sources its Pods are entitled to", which is also how the cross-namespace grant is enforced without trusting the kubelet or the Pod's creator.
- **A shared in-tree registry client and egress-checked transport** (`pkg/checkpoint/{registry,egress}`) carry all registry traffic; tenant-store requests are checked against a destination policy on every connection.
- **kubectl** gains `kubectl checkpoint` and `kubectl checkpoint download`.

## Technical Context

**Language/Version**: Go 1.27 (`go.mod`); protobuf for the CRI API

**Primary Dependencies**: Existing only — `k8s.io/apiserver`, `k8s.io/apimachinery`, `k8s.io/client-go`, `k8s.io/component-base`, `k8s.io/cri-api`, `k8s.io/kubectl`; already-vendored `github.com/opencontainers/image-spec`, `github.com/opencontainers/go-digest`, `github.com/distribution/reference`. No new modules (research R4).

**Storage**: etcd for the four new kinds (via the generic registry); archives in OCI registries; node-local scratch and digest cache under `<kubelet root>/checkpoints/`

**Testing**: `make test` unit tests beside each package; `make test-integration WHAT=./test/integration/checkpoint` (real apiserver + controller, in-process TLS registry, fake node identity); `test/integration/etcd` and API round-trip fixtures; node e2e in `test/e2e_node` with `criproxy`; cluster e2e in `test/e2e/node`; `make verify`

**Target Platform**: Linux control plane and Linux nodes with a CRIU-capable runtime. Windows nodes do not declare the node feature and never receive `restoreFrom` Pods.

**Project Type**: Distributed system change spanning existing binaries (kube-apiserver, kube-controller-manager, kubelet, kubectl) and staging API modules

**Performance Goals**: store `Ready` reported ≤ 70 s after creation or breakage (SC-005: 60 s interval + 10 s budget); one checkpoint restorable by ≥ 40 concurrent replicas (SC-004: per-node digest cache, single-flight fetch); restore ≤ 10 % of cold-start for the reference workload (SC-003); archive downloads do not delay other API requests (FR-038)

**Constraints**: gate off ⇒ behaviour identical to the previous release (SC-013); no silent cold start under version skew (research R9); archives up to 64 GiB streamed, never buffered; tenant-store traffic confined by egress policy in three binaries; `staging/` must not import `k8s.io/kubernetes`; generated files only via `make update`; no `go mod tidy`; license boilerplate on every `.go` file

**Scale/Scope**: 4 new kinds + 2 field additions + 1 CRI field; ~7 new packages; touches ~12 existing packages; probe load = one 3-request probe per store per minute; capture/restore load bounded per node by the one-per-container rule and the cache size

No `NEEDS CLARIFICATION` items remain; each was decided in [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled template: it defines no principles, so it imposes no gates. The repository's own rules (`AGENTS.md`) are used as the gates instead.

| Gate (source: `AGENTS.md`) | Pre-research | Post-design | Notes |
|---|---|---|---|
| Generated files not hand-edited | PASS | PASS | Types, proto, feature gates, RBAC fixtures, OpenAPI, clients all regenerated with `make update`. |
| `go.mod` / `go.work` not hand-edited; no `go mod tidy` | PASS | PASS | No new dependency (R4). |
| Staging is the source of truth; no `k8s.io/kubernetes` imports from staging | PASS | PASS | Versioned types in `staging/src/k8s.io/api/checkpoint`; registry/egress packages live in `pkg/` and are used only by `k8s.io/kubernetes` binaries; kubectl talks to the API only. |
| License boilerplate on every `.go` file | PASS | PASS | |
| Changes focused and reviewable | PASS | PASS | Large feature; the structure below maps to independently mergeable slices following the spec's story priorities. |
| Tests added where they carry weight | PASS | PASS | See Testing; security rules get integration tests. |
| Packages lowercase, single word, match directory | PASS | PASS | `checkpoint`, `containercheckpoint`, `registry`, `egress`. |

No violations; Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-container-checkpoint-restore/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── api.md                  # checkpoint.k8s.io/v1alpha1 REST surface, archive subresource
│   ├── access.md               # default roles, virtual verbs, node authorizer, NodeRestriction
│   ├── pod-restore.md          # restoreFrom, Job field, kubelet capture/restore, CRI additions
│   ├── store-and-artifact.md   # OCI artifact, import rules, probe, egress rules, deletion
│   ├── kubectl.md              # kubectl checkpoint / download
│   └── operations.md           # gates, configuration, events, metrics, audit
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
# API types
staging/src/k8s.io/api/checkpoint/v1alpha1/         # NEW versioned types, register, doc
staging/src/k8s.io/api/core/v1/types.go             # Container.RestoreFrom (+ EphemeralContainerCommon parity)
staging/src/k8s.io/api/batch/v1/types.go            # JobSpec.CheckpointOnEviction
pkg/apis/checkpoint/                                # NEW internal types, install, v1alpha1 conversion/defaults
pkg/apis/checkpoint/validation/                     # NEW
pkg/apis/core/{types.go,validation/}                # restoreFrom, policy annotation
pkg/apis/batch/{types.go,validation/}               # checkpointOnEviction
pkg/api/pod/util.go, pkg/api/job/                   # drop disabled fields
pkg/features/kube_features.go                       # ContainerCheckpointAPI (+ dependency map)
test/compatibility_lifecycle/reference/versioned_feature_list.yaml

# kube-apiserver
pkg/registry/checkpoint/
├── rest/                                           # NEW storage provider for the group
├── containercheckpoint/{strategy.go,storage/}      # NEW; storage incl. status + archive streamer
├── checkpointstore/, clustercheckpointstore/       # NEW
└── checkpointrestoregrant/                         # NEW
pkg/controlplane/instance.go                        # register provider + group version
pkg/kubeapiserver/default_storage_factory_builder.go, cmd/kube-apiserver/app/aggregator.go
plugin/pkg/admission/containercheckpoint/           # NEW purpose authz, defaults, holds, single default store
pkg/kubeapiserver/options/plugins.go                # register the plugin
plugin/pkg/admission/noderestriction/               # node status rules, mirror-pod rule
plugin/pkg/auth/authorizer/node/                    # graph vertices/edges, selector-scoped list/watch
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/    # default roles, checkpoint-responder, controller role
pkg/printers/internalversion/printers.go            # table columns
hack/lib/init.sh, hack/.import-aliases, test/integration/etcd/data.go

# Shared libraries
pkg/checkpoint/registry/                            # NEW minimal OCI distribution client
pkg/checkpoint/egress/                              # NEW destination policy + checked transport, redaction
pkg/checkpoint/artifact/                            # NEW media types, repository layout, reference checks

# kube-controller-manager
pkg/controller/containercheckpoint/                 # NEW capture scheduling, import, TTL, cleanup, probes, responder
pkg/controller/containercheckpoint/config/          # NEW component config
cmd/kube-controller-manager/app/{checkpoint.go,controllermanager.go}
cmd/kube-controller-manager/app/options/containercheckpointcontroller.go
cmd/kube-controller-manager/names/controller_names.go
pkg/controller/job/                                 # responder injection, restoreFrom on replacements

# kubelet
pkg/kubelet/containercheckpoint/                    # NEW capture manager, uploader, restore resolver, cache
pkg/kubelet/kubelet.go                              # wiring; opt-out in CheckpointContainer
pkg/kubelet/kuberuntime/kuberuntime_container.go    # restore path in startContainer, post-create check
pkg/kubelet/apis/config/                            # KubeletConfiguration.containerCheckpoint
staging/src/k8s.io/kubelet/config/v1beta1/types.go
staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto      # ContainerRestoreConfig, RuntimeFeatures bit
staging/src/k8s.io/cri-client/, staging/src/k8s.io/cri-api/pkg/apis/testing/
staging/src/k8s.io/component-helpers/nodedeclaredfeatures/features/containercheckpointapi/   # NEW

# Clients and CLI
staging/src/k8s.io/client-go/                       # generated clientset/informers/listers/applyconfigs + GetArchive expansion
staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/      # NEW
staging/src/k8s.io/kubectl/pkg/cmd/cmd.go, staging/src/k8s.io/kubectl/pkg/describe/describe.go

# Tests
test/integration/checkpoint/                        # NEW
test/e2e_node/checkpoint_container.go               # extended
test/e2e/node/                                      # NEW cluster e2e file
```

**Structure Decision**: No new binary or module. The feature follows the layout the repository already uses for an alpha API group with a controller (`lifecycle.k8s.io`: `staging/src/k8s.io/api/<group>`, `pkg/apis/<group>`, `pkg/registry/<group>`, `pkg/controller/<name>`, `cmd/kube-controller-manager/app/<group>.go`). The only new top-level area is `pkg/checkpoint/`, holding the three small libraries shared by kube-apiserver, kube-controller-manager and kubelet.

## Implementation Outline

Ordered so each slice is testable on its own and matches the spec's priorities. Requirement coverage in brackets.

| # | Slice | Contents | Covers |
|---|---|---|---|
| 0 | Foundations | Feature gate; API types, validation, storage, generated clients; `restoreFrom` and Job field with drop-disabled logic; printers; etcd/round-trip fixtures | FR-001, FR-003, FR-013, FR-020, FR-035, FR-045 |
| 1 | Shared libraries | `pkg/checkpoint/{artifact,registry,egress}` with unit tests for redirects, realms, rebinding, redaction | FR-007, FR-017, FR-018 |
| 2 | Access | Default roles, `checkpoint-responder`, admission plugin, node authorizer, NodeRestriction | FR-019, FR-022, FR-028 – FR-032, FR-039 – FR-043 |
| 3 | Capture + download (US1, US3) | Controller capture scheduling; kubelet capture manager and uploader; opt-out; `archive` subresource; `kubectl checkpoint` + `download` | FR-002, FR-004 – FR-008, FR-036 – FR-038, FR-044 |
| 4 | Restore (US2) | CRI field; kubelet restore path and cache; node declared feature; grants end-to-end | FR-021 – FR-027 |
| 5 | Stores (US4) | Probe loop, conditions, tenant-store paths in kubelet and apiserver | FR-014 – FR-016 |
| 6 | Retention (US5) | TTL expiry, archive cleanup finalizer, forensic flow in kubectl | FR-029 – FR-034 |
| 7 | Import (US6) | Manifest inspection, reference confinement | FR-009 – FR-012 |
| 8 | Migration (US7) | Pod termination after upload; eviction responder; Job controller changes | FR-004, FR-048 |
| 9 | Observability + config | Metrics, events, component config and flags, docs strings | FR-046, FR-047 |

Slice 2 lands before any slice that moves archive bytes, so no intermediate state exposes archives without the access rules.

## Decisions needing owner review

Taken without anyone to ask; full reasoning in [research.md](./research.md).

| # | Decision | Ref |
|---|---|---|
| 1 | Restore requires container runtimes to implement a new CRI field; until they do, restore fails visibly | R6 |
| 2 | `Migration` stops the whole Pod after upload, not just the container; work after the capture point is discarded | R11 |
| 3 | Automatic migration hooks into the Eviction API, so it also needs `EvictionRequestAPI` | R11 |
| 4 | A restored container that restarts after its grant is withdrawn does not come back | R7 |
| 5 | A namespace holding an unexpired forensic checkpoint cannot finish deleting | R8 |
| 6 | With the gate on, the legacy `/checkpoint` endpoint refuses opted-out Pods | R12 |
| 7 | Imports must use this feature's OCI artifact envelope | R3 |
| 8 | Kubelets refuse tenant stores until the operator states the cluster's address ranges | R5 |
| 9 | Deleting a store before its checkpoints orphans their archives (warning event) | R14 |
| 10 | Grants list namespaces and checkpoint names explicitly; no selectors or wildcards in Alpha | R7 |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
