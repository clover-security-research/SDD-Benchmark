# Implementation Plan: Container Checkpoint & Restore API

**Branch**: `001-container-checkpoint-restore` | **Date**: 2026-12-13 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-container-checkpoint-restore/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a namespaced `checkpoint.k8s.io/v1alpha1` API (`ContainerCheckpoint`, `CheckpointStore`,
`ClusterCheckpointStore`) and a core `Container.restoreFrom` field, behind the new Alpha gate
`ContainerCheckpointAPI` (1.39, off, depends on `ContainerCheckpoint`). A kube-controller-manager controller
validates, queues and assigns captures to the Pod's node, imports external archives, enforces TTL and forensic holds
and deletes cluster-written archives; a second controller probes stores. The kubelet captures via the existing CRI
`CheckpointContainer`, pushes the unmodified tar as an OCI 1.1 artifact, and restores by fetching and
digest-verifying the archive, comparing its recorded runtime settings against the container's effective CRI config
(refusing restores that need more privilege), and creating the container through a new CRI
`ContainerConfig.restore` field. Authorization is layered: RBAC + purpose-specific custom verbs checked in a new
`ContainerCheckpoint` admission plugin, cross-namespace restore grants enforced at Pod admission, node authorizer
graph and kubelet, and NodeRestriction limiting kubelets to status of checkpoints assigned to them. All control-plane
and node egress to user-supplied registries goes through one SSRF-guarded OCI client. Decisions: [research.md](./research.md).

## Technical Context

**Language/Version**: Go 1.27.4 (`.go-version`), Protocol Buffers v3 for CRI

**Primary Dependencies**: in-tree only — `k8s.io/apiserver` generic registry, `k8s.io/client-go` informers/workqueue,
`k8s.io/component-base` (feature gates, metrics), `k8s.io/cri-api`; vendored `github.com/opencontainers/image-spec`,
`github.com/opencontainers/go-digest`, `github.com/distribution/reference`. No new third-party dependency
(research R14).

**Storage**: etcd via generic registry for the three new kinds; archives in external OCI registries; node-local
archive cache under kubelet root dir.

**Testing**: `go test` via `make test`; integration via `make test-integration` (`test/integration/containercheckpoint`);
node e2e (`test/e2e_node`, extend `checkpoint_container.go`); cluster e2e (`test/e2e/node`,
`[Feature:ContainerCheckpointAPI]`); `make verify` (codegen, featuregates, api-groups, boilerplate, lint).

**Target Platform**: Linux nodes with CRIU-capable runtime (containerd ≥ 2.0 / CRI-O ≥ 1.25 for capture;
`RuntimeFeatures.container_restore` for restore). Windows: gate has no effect; kubelet reports `RestoreFailed
(RuntimeUnsupported)`.

**Project Type**: Distributed system component changes (API server, controller-manager, kubelet, admission/authz
plugins, CRI API, kubectl) in the Kubernetes monorepo.

**Performance Goals**: cached restore within 20% of runtime restore (SC-002); 4 GiB forensic capture held in < 5 min
(SC-003); store status within 90 s (SC-004); archive cleanup within 10 min (SC-008). Archive data never transits
the apiserver except for explicit downloads; imports stream without touching controller disk.

**Constraints**: off-by-default Alpha with field gating; no change to `nodes/checkpoint`; generated files only via
`make update`; go.mod via `hack/pin-dependency.sh` (none needed); staging never imports `k8s.io/kubernetes`;
archives treated as Secret-equivalent; probe timeout 10 s; max archive 64 GiB default.

**Scale/Scope**: ~3 new API kinds, 1 core field, 1 CRI field + feature flag, 2 controllers, 1 admission plugin,
node authorizer + NodeRestriction extensions, 1 kubelet subsystem, 1 kubectl command group. Expect O(10–100)
checkpoints per namespace, archives 100 MiB–64 GiB.

No NEEDS CLARIFICATION remain; all were resolved in [research.md](./research.md) (R1–R21).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholders only), so there are no ratified
principles to gate on. The binding project rules are those in `AGENTS.md`; they are used as the gate instead:

| Gate (from AGENTS.md) | Pre-design | Post-design | How the plan complies |
|---|---|---|---|
| Generated files read-only (`zz_generated.*`, `generated.pb.go`, CRI `api.pb.go`, clients/listers/applyconfigs, OpenAPI) | PASS | PASS | All produced via `make update` / `hack/update-codegen.sh`; tasks must never hand-edit them |
| go.mod/go.work generated; no `go mod tidy` | PASS | PASS | No new module dependency (R14); if one were added it goes through `hack/pin-dependency.sh` + `hack/update-vendor.sh` |
| Staging is source of truth; no `k8s.io/kubernetes` imports from staging | PASS | PASS | Versioned types in `staging/src/k8s.io/api/checkpoint/v1alpha1`, CRI in `staging/src/k8s.io/cri-api`, kubectl in `staging/src/k8s.io/kubectl`, kubelet/KCM config in their staging config modules. Shared OCI/egress client lives in `pkg/checkpoint/registry` and is used only by non-staging code (kubectl downloads via the apiserver and needs no registry client) |
| Boilerplate header on every `.go` file | PASS | PASS | Enforced by `hack/verify-boilerplate.sh` |
| Focused, reviewable changes | PASS | PASS | Work is split into independently mergeable slices (see Structure Decision) |
| Tests added/updated; no trivial coverage tests | PASS | PASS | Tests target security boundaries and behaviour (R21, [quickstart.md](./quickstart.md)) |
| Error messages actionable and specific | PASS | PASS | Every reason/message in contracts names the object, URL/status or missing permission and the fix |
| Packages lowercase single word matching directory | PASS | PASS | `checkpoint`, `containercheckpoint`, `checkpointstore`, `checkpointrestore`, `registry` |

Kubernetes process gates also applied: API review for a new group (KEP-2008 update, PRR for Alpha), feature gate
registered with versioned spec and dependency, prerelease-lifecycle tags on all new types.

Result: **PASS** (pre- and post-design). No violations, so Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-container-checkpoint-restore/
├── plan.md              # This file
├── research.md          # Phase 0 decisions R1–R21
├── data-model.md        # Phase 1 entities, validation, state machine
├── quickstart.md        # Phase 1 validation guide
├── contracts/
│   ├── checkpoint-api.md     # REST resources, subresources, Go type sketches, Pod restoreFrom
│   ├── authorization.md      # RBAC roles, custom verbs, admission, node authorizer, NodeRestriction
│   ├── cri.md                # CRI RuntimeFeatures.container_restore, ContainerConfig.restore
│   ├── archive-format.md     # OCI artifact, paths, deletion
│   ├── kubectl.md            # kubectl alpha checkpoint
│   ├── configuration.md      # feature gate, KCM/apiserver/kubelet config
│   └── observability.md      # metrics, Events, audit
├── checklists/requirements.md
└── tasks.md             # Phase 2 (/speckit-tasks, not created here)
```

### Source Code (repository root)

```text
# API types (internal + versioned) — generated code via `make update`
pkg/apis/checkpoint/{doc.go,register.go,types.go}
pkg/apis/checkpoint/install/install.go
pkg/apis/checkpoint/v1alpha1/{doc.go,register.go,defaults.go}
pkg/apis/checkpoint/validation/validation.go
staging/src/k8s.io/api/checkpoint/v1alpha1/{doc.go,register.go,types.go}
pkg/apis/core/types.go, staging/src/k8s.io/api/core/v1/types.go          # Container.RestoreFrom
pkg/apis/core/validation/validation.go                                   # restoreFrom rules
pkg/api/pod/util.go                                                      # dropDisabledFields for restoreFrom
pkg/controlplane/instance.go, pkg/controlplane/import_known_versions.go  # register group (alpha, disabled by default)
pkg/kubeapiserver/options/                                               # egress flags; admission plugin ordering

# Registry (apiserver storage + subresources)
pkg/registry/checkpoint/rest/storage_checkpoint.go
pkg/registry/checkpoint/containercheckpoint/{strategy.go,storage/storage.go,archive.go,retention.go}
pkg/registry/checkpoint/checkpointstore/{strategy.go,storage/storage.go}
pkg/registry/checkpoint/clustercheckpointstore/{strategy.go,storage/storage.go}

# Shared registry client + SSRF guard (apiserver, KCM, kubelet)
pkg/checkpoint/registry/{egress.go,client.go,auth.go,redact.go,archive.go}

# Admission / authorization
plugin/pkg/admission/containercheckpoint/admission.go
plugin/pkg/admission/noderestriction/admission.go                        # checkpoint status rules
plugin/pkg/auth/authorizer/node/{graph.go,graph_populator.go,node_authorizer.go}
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/{policy.go,controller_policy.go}  # roles, testdata/*.yaml regenerated
pkg/kubeapiserver/options/plugins.go                                     # register plugin

# Controllers
pkg/controller/containercheckpoint/{controller.go,queue.go,importer.go,cleanup.go,hold.go,metrics.go}
pkg/controller/checkpointstore/{controller.go,probe.go,metrics.go}
pkg/controller/job/job_controller.go, pkg/controller/job/checkpoint_migration.go   # migrate-on-eviction responder
cmd/kube-controller-manager/app/{checkpoint.go,controller_descriptor.go}
cmd/kube-controller-manager/app/options/containercheckpointcontroller.go
staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go
pkg/controller/containercheckpoint/config/{types.go,v1alpha1/defaults.go,v1alpha1/conversion.go}

# Kubelet
pkg/kubelet/checkpointrestore/{capture.go,restore.go,compare.go,cache.go,archive.go,metrics.go}
pkg/kubelet/kubelet.go                       # wire worker, cache GC
pkg/kubelet/kuberuntime/kuberuntime_container.go   # set ContainerConfig.restore, waiting reasons
pkg/kubelet/images/image_gc_manager.go       # include checkpoint cache in disk GC
staging/src/k8s.io/kubelet/config/v1beta1/types.go, pkg/kubelet/apis/config/{types.go,validation/}

# CRI
staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto      # api.pb.go regenerated
staging/src/k8s.io/cri-api/pkg/apis/testing/fake_runtime_service.go
pkg/kubelet/container/testing/fake_runtime.go

# Feature gate
pkg/features/kube_features.go
test/compatibility_lifecycle/reference/versioned_feature_list.yaml (generated)

# kubectl
staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/{checkpoint.go,import.go,download.go}
staging/src/k8s.io/kubectl/pkg/cmd/alpha.go

# Tests
test/integration/containercheckpoint/
test/e2e_node/checkpoint_container.go (extend), test/e2e_node/checkpoint_restore_test.go
test/e2e/node/checkpoint_api.go
cluster/gce/gci/configure-helper.sh                     # audit policy entries
```

**Structure Decision**: Follow existing monorepo layout exactly as the `lifecycle.k8s.io` group did
(`pkg/apis/lifecycle`, `pkg/registry/lifecycle`, `pkg/controller/evictionrequest`). Suggested PR slices, each
independently reviewable and testable: (1) feature gate + API types + registry + validation + bootstrap RBAC;
(2) admission plugin, NodeRestriction and node authorizer; (3) `pkg/checkpoint/registry` + store controller;
(4) CRI fields; (5) kubelet capture + checkpoint controller; (6) restore (Pod field, kubelet restore, comparator);
(7) import, download subresource, kubectl; (8) Job migration hook; (9) e2e, audit policy, docs.

## Phase 0: Research — complete

[research.md](./research.md) resolves: API shape (R1), purpose-scoped authorization (R2), forensic hold (R3–R4),
grants (R5), CRI restore contract (R6), archive format/paths (R7–R8), import scoping (R9), privilege comparison (R10),
cache (R11), capture and queueing (R12–R13), SSRF-guarded client (R14), credentials (R15), Job hook (R16), restart
semantics (R17), kubectl placement (R18), gates/config (R19), observability (R20), testing (R21).

Decisions that refine the spec (all consistent with its requirements; flagged for KEP review):
- `kubectl checkpoint` ships as `kubectl alpha checkpoint` for Alpha (R18).
- Forensic checkpoints reject a non-empty `storeRef` instead of ignoring it (R4).
- `spec.retentionPeriod` added alongside `retainUntil` to express "capture time + N" exactly (R3).
- Job opt-in is a pod-template annotation using the `EvictionRequestAPI` responder protocol (R16).
- Cross-namespace admission errors do not distinguish "missing" from "not granted" (R5).

## Phase 1: Design & Contracts — complete

- [data-model.md](./data-model.md): entities, field validation, mutability, conditions, finalizers, state machine.
- [contracts/](./contracts/): API, authorization, CRI, archive format, kubectl, configuration, observability.
- [quickstart.md](./quickstart.md): unit/integration commands, local-cluster scenario matrix mapped to user stories
  and success criteria, node e2e, gate-off check.

### Requirement → design traceability (abridged)

| FR | Where |
|---|---|
| 001–008 capture | controller queue/assign (R13), kubelet capture worker (R12), NodeRestriction, data-model state machine |
| 009–011 import | R9, archive-format.md, admission import scope check |
| 012–016 stores | data-model §2–3, store controller (R14), egress guard, authorization.md |
| 017–025 restore | core `restoreFrom`, admission grant check (R5), node graph, comparator (R10), cache (R11), CRI contract |
| 026–031 forensics/lifetime | custom verbs (R2), hold (R3), forensic store (R4), cleanup finalizer (archive-format.md) |
| 032–035 download/access | `/archive`, `/forensicarchive`, bootstrap roles, `nodes/checkpoint` untouched |
| 036 CLI | contracts/kubectl.md |
| 037–039 rollout/observability | contracts/configuration.md, contracts/observability.md |

## Risks

- **Runtime support for `ContainerConfig.restore`**: needs containerd/CRI-O changes; Alpha e2e may run only on
  CRI-O/containerd builds that implement it. Mitigated by the explicit capability flag and clean `RestoreFailed`.
- **Comparator false positives** (`RestoreSettingsExceedPod` on runtime-default mounts such as `/dev/shm`,
  `/etc/hosts`): maintain an allowlist of runtime-generated mounts, table-tested per runtime.
- **Registry DELETE unsupported** on some registries: surfaced as `ArchiveDeletionFailed`; documented.
- **Import streaming cost in KCM**: bounded by `concurrentImportSyncs` and `maxArchiveSize`.
- **Namespace deletion blocked by forensic holds**: intentional; documented with the operator `release` path.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
