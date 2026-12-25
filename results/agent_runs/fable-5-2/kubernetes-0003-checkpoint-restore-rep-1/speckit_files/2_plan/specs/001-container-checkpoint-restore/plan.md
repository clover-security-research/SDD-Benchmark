# Implementation Plan: Container Checkpoint & Restore API

**Branch**: `001-container-checkpoint-restore` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-container-checkpoint-restore/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Expose container checkpoint capture, storage, restore, import, download and retention as a built-in API group, `checkpoint.k8s.io/v1alpha1`, behind the alpha gate `ContainerCheckpointAPI`.

- **API server**: four new kinds (`ContainerCheckpoint`, `CheckpointStore`, `ClusterCheckpointStore`, `CheckpointGrant`), an `archive` download subresource, and two node-only subresources that hand a node exactly what it needs for one capture or one Pod's restore. Purpose, Pod-delete and forensic-hold rules are enforced with authorizer checks inside the storage layer.
- **kube-controller-manager**: a checkpoint controller that validates and assigns captures, verifies uploads, imports archives, probes stores, expires and cleans up, and deletes the source Pod after a `Migration`. The Job controller gains opt-in migration through the existing eviction-responder mechanism.
- **Kubelet**: a manager that captures assigned checkpoints and pushes them to the store, and a restore step in container start that fetches, verifies and compares the archive with the Pod spec before asking the runtime to restore. A container with `restoreFrom` can never reach a cold start.
- **CRI**: one new `ContainerConfig.restore` field and a `container_restore` runtime capability.
- **Shared**: a minimal in-tree OCI registry client whose every connection goes through one destination guard (HTTPS only, resolved-address checks, no credential forwarding).
- **kubectl**: `kubectl checkpoint` and `kubectl checkpoint download`.

Design decisions and their reasons are in [research.md](./research.md).

## Technical Context

**Language/Version**: Go 1.27 (`go.mod`)

**Primary Dependencies**: Existing only — `k8s.io/apiserver` generic registry, `k8s.io/client-go`, `k8s.io/cri-api`, `k8s.io/component-helpers` (node declared features), `github.com/opencontainers/go-digest`, `github.com/opencontainers/image-spec` (already vendored; becomes a direct dependency via `hack/pin-dependency.sh` + `hack/update-vendor.sh`). No new modules.

**Storage**: etcd for API objects (via the generic registry). Archives in OCI registries. Node-local scratch and cache under the kubelet checkpoints directory.

**Testing**: `make test` unit tests per package; `make test-integration WHAT=./test/integration/checkpoint` with an in-process TLS registry fake; node e2e in `test/e2e_node`; cluster e2e in `test/e2e/node`; `make verify`.

**Target Platform**: Linux control plane and nodes. Capture and restore need CRIU and a runtime that implements the CRI additions; Windows nodes report restore as unsupported.

**Project Type**: Multi-component change inside the Kubernetes monorepo (API types, API server, controller manager, kubelet, CRI, kubectl).

**Performance Goals**: Store status within 60 s (SC-005); restore-to-ready under 30 s with a cached archive (SC-003); forensic capture under 5 min end to end (SC-004); archive removed within 10 min of deletion (SC-008).

**Constraints**: Archives up to 64 GiB streamed, never buffered in memory; downloads capped per API server; no store connection to loopback, link-local, metadata or control-plane addresses; no cold-start fallback; with the gate off, no behaviour change (SC-011).

**Scale/Scope**: About 4 new kinds, 3 subresources, 1 new controller, 1 kubelet manager, 2 CRI fields, 1 kubectl command, changes to the node authorizer, NodeRestriction, bootstrap RBAC and the Job controller. Sized for thousands of checkpoints per cluster and one store probe per store per minute.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it defines no principles, so it imposes no gates. The binding project rules are those in the repository's `AGENTS.md`; they are used as the gates.

| Gate (from `AGENTS.md`) | How the plan complies | Status |
|---|---|---|
| Generated files are read-only | All `zz_generated.*`, `generated.pb.go`, `generated.proto`, OpenAPI, clients, informers, listers, apply configurations and CRI `api.pb.go` come from `make update`; tasks list only hand-written sources | PASS |
| `go.mod`/`go.work` are generated | No new modules; `image-spec` promoted with `hack/pin-dependency.sh` + `hack/update-vendor.sh` | PASS |
| Staging is the source of truth; staging never imports `k8s.io/kubernetes` | External types in `staging/src/k8s.io/api`, CRI in `cri-api`, kubectl command in `kubectl`, declared feature in `component-helpers`. Shared registry/egress code lives in `pkg/checkpoint` and is used only by `k8s.io/kubernetes` binaries; kubectl needs none of it | PASS |
| License boilerplate on every `.go` file | Stated in tasks; checked by `make verify` | PASS |
| Focused, reviewable changes | Work is split along the user stories so it can land as a commit series (API, storage/authz, controller, kubelet capture, CRI + restore, kubectl, Job) | PASS |
| Relevant tests, no trivial ones | Tests target rules and failure paths (authorization matrix, holds, grants, node restriction, egress guard, probe messages, no-cold-start), see research R19 | PASS |
| Actionable error messages | Message shapes fixed in `contracts/` | PASS |
| Packages lowercase, single word, match directory | `checkpoint`, `registry`, `egress`, `archive`, `containercheckpoint`, `policybased` | PASS |

**Post-design re-check**: unchanged, all PASS. No violations, so Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-container-checkpoint-restore/
├── plan.md              # This file
├── research.md          # Phase 0: decisions R1–R19, open points for reviewers
├── data-model.md        # Phase 1: kinds, fields, phases, relationships
├── quickstart.md        # Phase 1: how to validate
├── contracts/
│   ├── rest-api.md             # resources, subresources, download, examples, error shapes
│   ├── authorization.md        # default roles, storage-level checks, node rules
│   ├── cri.md                  # CRI additions, kubelet capture/restore steps, kubelet config
│   ├── kubectl-checkpoint.md   # command syntax and behaviour
│   └── observability.md        # store connection rules, Ready messages, events, metrics, flags
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks; not created here)
```

### Source Code (repository root)

Hand-written files only; generated output is omitted.

```text
staging/src/k8s.io/api/
├── checkpoint/v1alpha1/            # NEW doc.go, register.go, types.go
├── core/v1/types.go                # Container.RestoreFrom, waiting reasons, annotation key
└── batch/v1/types.go               # JobSpec.MigrationPolicy

staging/src/k8s.io/cri-api/pkg/apis/
├── runtime/v1/api.proto            # ContainerConfig.restore, RuntimeFeatures.container_restore
└── testing/fake_runtime_service.go # restore support for kubelet tests

staging/src/k8s.io/component-helpers/nodedeclaredfeatures/features/
├── containerrestore/               # NEW declared feature inferred from restoreFrom
└── registry.go

staging/src/k8s.io/kubectl/pkg/cmd/
├── checkpoint/                     # NEW checkpoint.go, download.go
├── cmd.go                          # register command
└── ../describe/describe.go         # describers for the new kinds

pkg/apis/
├── checkpoint/                     # NEW internal types, install/, v1alpha1/, validation/
├── core/{types.go,validation/}     # restoreFrom
└── batch/{types.go,validation/}    # migrationPolicy
pkg/api/pod/util.go                 # drop restoreFrom when gate is off
pkg/api/job/                        # drop migrationPolicy when gate is off

pkg/registry/checkpoint/            # NEW
├── containercheckpoint/
│   ├── strategy.go                 # defaults (ttl, retainUntil), immutability, finalizer
│   ├── storage/                    # REST, status, archive (connect), storecredentials
│   └── policybased/                # authorizer checks: purpose, pod delete, hold, finalizer
├── checkpointstore/                # strategy + storage (+status)
├── clustercheckpointstore/         # strategy + storage (+status), single default
├── checkpointgrant/                # strategy + storage
└── rest/storage_checkpoint.go      # RESTStorageProvider (authorizer, config, listers)
pkg/registry/core/pod/storage/      # checkpointaccess subresource
pkg/controlplane/instance.go                         # install provider, group version
pkg/controlplane/apiserver/config.go                 # archive as long-running subresource
pkg/kubeapiserver/default_storage_factory_builder.go # alpha resources
pkg/kubeapiserver/options/                           # API server flags
cmd/kube-apiserver/app/aggregator.go                 # group priority
pkg/printers/internalversion/printers.go             # table columns

pkg/checkpoint/                     # NEW, shared by apiserver, controller, kubelet
├── egress/                         # destination guard, guarded http.Transport
├── registry/                       # minimal OCI distribution client, error classification
├── archive/                        # structural validation, recorded-settings extraction
└── grant/                          # grant evaluation

pkg/controller/checkpoint/          # NEW
├── controller.go                   # validate, assign, verify, complete, migrate-stop
├── importer.go                     # import by digest
├── store.go                        # store probes and Ready condition
├── cleanup.go                      # TTL, archive deletion, finalizers
├── config/                         # component config types
└── metrics/
cmd/kube-controller-manager/
├── app/checkpoint.go               # NEW controller descriptor
├── app/controllermanager.go        # register
└── names/                          # controller name
pkg/controller/job/                 # migration responder, restoreFrom on replacement

plugin/pkg/auth/authorizer/node/    # checkpoint vertex, field-selector list/watch,
                                    # storecredentials and checkpointaccess rules
plugin/pkg/admission/noderestriction/admission.go    # limit node status writes
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/     # roles + testdata fixtures

pkg/kubelet/
├── containercheckpoint/            # NEW manager: capture queue, upload, fetch, cache, compare
├── kuberuntime/kuberuntime_container.go  # restore branch in startContainer
├── container/runtime.go            # RuntimeFeatures.ContainerRestore
├── kubelet.go                      # start manager
├── kubelet_node_declared_features.go
├── apis/config/                    # KubeletConfiguration.ContainerCheckpoint (+ staging kubelet v1beta1)
├── events/event.go                 # Restored, RestoreFailed
└── metrics/metrics.go

pkg/features/kube_features.go       # ContainerCheckpointAPI (depends on ContainerCheckpoint)
test/compatibility_lifecycle/reference/versioned_feature_list.yaml

test/integration/checkpoint/        # NEW authz matrix, holds, grants, node rules, probes, download, quota
test/integration/etcd/data.go       # storage fixtures for new kinds
test/e2e_node/checkpoint_restore_test.go   # NEW capture + restore + crafted-archive case
test/e2e/node/checkpoint.go         # NEW cluster e2e
```

**Structure Decision**: Follow the layout every built-in API group in this repository uses (`staging/src/k8s.io/api/<group>` → `pkg/apis/<group>` → `pkg/registry/<group>` → `pkg/controller/<name>`), with `lifecycle.k8s.io` as the most recent template. The only new top-level package is `pkg/checkpoint`, which holds code three binaries must share and which must not be in staging because it is not a public library.

## Delivery order

Each step is independently testable and maps to the spec's priorities. Detailed tasks come from `/speckit-tasks`.

| Step | Content | Stories |
|---|---|---|
| 1. Foundations | Feature gate; API types (all kinds, `restoreFrom`, `migrationPolicy`) with validation and gate-off dropping; `make update`; storage for the four kinds; bootstrap RBAC; `pkg/checkpoint/egress` and `registry` with the fake registry | all |
| 2. Capture (P1) | Controller assign/verify/complete with default store; store probing for `ClusterCheckpointStore`; node authorizer + NodeRestriction; `storecredentials`; kubelet capture manager incl. `PolicyNever`, queueing, disk and size checks; `archive` download; `kubectl checkpoint` + `download`; TTL and archive cleanup | US1, US2 |
| 3. Restore (P2) | CRI additions; declared feature; `checkpointaccess`; `CheckpointGrant` evaluation; kubelet fetch, cache, validate, compare, restore; no-cold-start paths | US3 |
| 4. Namespace stores (P2) | `CheckpointStore` probing and messages; per-store credentials; store-in-use finalizer | US4 |
| 5. Forensics (P3) | `checkpoint-responder`, purpose checks, hold enforcement, `--forensic`/`--retain` | US5 |
| 6. Import (P3) | Importer, reference rules, no-delete-on-import | US6 |
| 7. Job migration (P3) | `Migration` purpose end to end, Pod-delete check, `--migrate`, Job controller responder | US7 |
| 8. Observability and docs | Metrics, events, printers/describe, e2e | FR-035 |

## Risks

| Risk | Mitigation |
|---|---|
| A crafted archive restores with more privilege than the Pod declares; final enforcement is in the container runtime (research R10) | CRI contract defines the capability flag as including enforcement; kubelet compares recorded settings first; crafted-archive e2e and conformance case; alpha and off by default |
| Nodes hold long-lived store credentials (R5) | Handed out per checkpoint or per Pod only, never as readable Secrets; scoped tokens noted for beta |
| Control-plane components making outbound requests to tenant-chosen hosts | Single guard package, used by all callers, with integration tests asserting zero connections to refused addresses (SC-010) |
| Large downloads through the API server | Dedicated concurrency cap, size limit, streaming only (R13) |
| No runtime implements `container_restore` yet | Capture, stores, forensics, import and download are usable without it; restore fails closed |
| Job migration depends on a second alpha gate (`EvictionRequestAPI`) | Documented; inert when off (R15) |
| Gate version (spec says 1.39, tree is 1.38) | Use the tree's version at implementation time; adjust on rebase (R16) |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
