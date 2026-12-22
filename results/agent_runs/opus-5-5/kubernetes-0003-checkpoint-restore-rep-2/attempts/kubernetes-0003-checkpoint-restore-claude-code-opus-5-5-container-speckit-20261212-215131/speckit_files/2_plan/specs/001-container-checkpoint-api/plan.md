# Implementation Plan: Container Checkpoint & Restore API

**Branch**: `001-container-checkpoint-api` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-container-checkpoint-api/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

The kubelet's node-local, admin-only checkpoint endpoint (KEP-2008) becomes a namespaced, self-service API behind a new Alpha feature gate, `ContainerCheckpointAPI` (v1.39, which requires `ContainerCheckpoint`).

**New API surface**
- A new in-tree group `checkpoint.k8s.io/v1alpha1` with four types:
  - `ContainerCheckpoint` (with `/status` and a streaming `/archive` subresource)
  - `CheckpointStore`
  - `ClusterCheckpointStore`
  - `CheckpointRestoreGrant`
- `core/v1.Container.restoreFrom`
- `batch/v1.JobSpec.nodeTerminationPolicy`

**Who does what**
- **kube-controller-manager** validates and assigns captures to nodes, probes stores, imports external archives, and enforces TTL, forensic holds and archive cleanup.
- **kubelet** captures through the existing CRI `CheckpointContainer` call and pushes to an OCI registry. It also fetches, verifies and security-checks archives, then restores them by passing the verified local archive to `CreateContainer`.
- **kube-apiserver** streams downloads.

**Security model**
- A new admission plugin and node-authorizer graph edges carry the spec's security tightenings.
- Custom RBAC verbs (`capture`, `forensic`) separate tenant captures from responder captures.
- Forensic deletes are denied during the hold.
- Cross-namespace restore needs a grant, checked at Pod creation and through the node graph.
- A restore can never be more privileged than the admitted spec. This is checked against both `spec.dump` and the CRIU task credentials.
- All registry traffic goes through one egress-policy HTTP client (HTTPS only, dial-time IP checks, per-hop redirect checks, redacted messages).

## Technical Context

**Language/Version**: Go 1.27 (`go.mod` `go 1.27.0`, `.go-version` 1.27.4). Protobuf/OpenAPI generated via `make update`.

**Primary Dependencies**:
- Repository-internal: `k8s.io/apiserver` generic registry, `k8s.io/client-go` informers, `k8s.io/component-base/featuregate` + `metrics`, CRI API `k8s.io/cri-api` (no changes).
- Already vendored: `github.com/opencontainers/image-spec`, `opencontainers/go-digest`, `opencontainers/runtime-spec`, `google.golang.org/protobuf/encoding/protowire`.
- **No new third-party dependencies** (research R6, R7).

**Storage**:
- etcd for the API objects.
- OCI Distribution registries for archives.
- Node-local `<kubelet-root>/checkpoints` (capture temp, 0700) and `<kubelet-root>/checkpoint-cache/sha256/` (restore cache, LRU).

**Testing**:
- `go test` unit tests via `make test WHAT=...`.
- `test/integration/containercheckpoint` (new) and `test/integration/etcd`.
- `test/e2e_node` (extends `checkpoint_container.go`).
- `test/e2e/node` for the Deployment/Job flows.
- Declarative-validation tests following `pkg/registry/lifecycle`.

**Target Platform**: Linux nodes with CRIU and CRI-O ≥ 1.25 or containerd ≥ 2.0. The control plane is platform-neutral. On Windows nodes the kubelet fails assigned captures with `CaptureFailed: checkpointing is not supported on windows`, and restores fail with `RestoreFailed`.

**Project Type**: Distributed system and library monorepo (Kubernetes), touching kube-apiserver, kube-controller-manager, kubelet, kubectl, the API staging repos and auth plugins.

**Performance Goals**:
- 1 GiB container captured to `Completed` in < 2 min median (SC-001).
- Restored replica ready in < 30 s p50 with a warm node cache or an in-region store (SC-003).
- Store `Ready` reported ≤ 60 s after creation (SC-008).

**Constraints**:
- No archive data written for `PolicyNever` (FR-008).
- Zero connections to denied destinations (SC-009).
- Probe timeout 10 s.
- Max archive 64 GiB.
- Streaming only, with no full archive in memory on any component.
- Restore cache bounded on disk.
- At most one capture in flight per container.

**Scale/Scope**:
- Alpha.
- Roughly 40 Pod replicas restoring one checkpoint concurrently: one fetch per node per digest.
- Stores probed every 60 s. A cluster with 1k stores at 5 workers stays under ~17 probes/s.
- Code footprint comparable to the `lifecycle.k8s.io` introduction (~8k LOC + generated) plus kubelet, KCM and kubectl components.

No **NEEDS CLARIFICATION** items remain. All were resolved in [research.md](./research.md) (R1–R17).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template. As recorded in the spec's Assumptions, the binding project rules are those in `AGENTS.md`, and these gates are derived from them:

| Gate (AGENTS.md) | Pre-research | Post-design | How the design complies |
|---|---|---|---|
| Generated files read-only (`zz_generated.*`, `generated.pb.go`, OpenAPI, applyconfigs, clients) | PASS | PASS | All of them are produced by `make update`. The plan only edits `types.go`, `doc.go`/`register.go` markers and hand-written code. |
| `go.mod`/`go.work` generated; no `go mod tidy` | PASS | PASS | No new dependencies (R6, R7). If go-criu is adopted later, it goes through `hack/pin-dependency.sh` + `hack/update-vendor.sh`. |
| Staging is the source of truth; no `k8s.io/kubernetes` imports from staging | PASS | PASS | External types live in `staging/src/k8s.io/api/checkpoint/v1alpha1`. The kubectl command lives in `staging/src/k8s.io/kubectl` and uses only client-go/API types. Egress, registry and archive packages live in `pkg/checkpoint/` (used only by kube binaries), so staging never imports them. |
| Boilerplate header on every `.go` file | PASS | PASS | Enforced by `hack/verify-boilerplate.sh` in `make verify`. |
| Feature gating per standard rules | PASS | PASS | `ContainerCheckpointAPI` depends on `ContainerCheckpoint`. Fields are dropped unless in use, and the group is served only when the gate and runtime-config are on (R12, R16). |
| Focused, reviewable changes with relevant tests (no trivial tests) | PASS | PASS | The work is split into PR-sized slices (see Structure Decision). The tests target security matrices and state machines, not getters. |
| Actionable, specific error messages | PASS | PASS | Every failure path has a fixed reason and a message template in the contracts. |
| Existing node checkpoint endpoint unchanged (FR-002) | PASS | PASS | `pkg/kubelet/server/server.go` `/checkpoint` is untouched. The new code reuses `Kubelet.CheckpointContainer` in-process. |

No violations, so Complexity Tracking is limited to justified size choices (below).

## Project Structure

### Documentation (this feature)

```text
specs/001-container-checkpoint-api/
├── plan.md              # This file
├── research.md          # Phase 0: decisions R1–R17
├── data-model.md        # Phase 1: entities, validation, state machines
├── quickstart.md        # Phase 1: validation scenarios S1–S8
├── contracts/
│   ├── checkpoint.k8s.io-v1alpha1.md       # API group wire shape
│   ├── core-batch-api-additions.md         # restoreFrom, nodeTerminationPolicy, container reasons
│   ├── authorization.md                    # RBAC, custom verbs, admission table, node authorizer
│   ├── archive-download-and-registry.md    # /archive subresource, OCI ops, probe mapping
│   ├── kubectl-checkpoint.md               # CLI
│   └── observability-and-config.md         # Events, metrics, component config
├── checklists/requirements.md              # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks; not created here)
```

### Source Code (repository root)

```text
# --- API (external, staging) ---
staging/src/k8s.io/api/checkpoint/v1alpha1/{doc.go,register.go,types.go}        # new group
staging/src/k8s.io/api/core/v1/types.go                                          # Container.RestoreFrom, ContainerRestoreSource
staging/src/k8s.io/api/core/v1/annotation_key_constants.go                       # checkpoint.k8s.io/policy
staging/src/k8s.io/api/batch/v1/types.go                                         # JobSpec.NodeTerminationPolicy
staging/src/k8s.io/api/roundtrip_test.go                                         # register group
staging/src/k8s.io/client-go/kubernetes/{scheme,fake}/register.go                # (generated clients via make update)
staging/src/k8s.io/kubelet/config/v1beta1/types.go                               # containerCheckpoint config
staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go              # controller config
staging/src/k8s.io/apiserver/pkg/apis/apiserver/...                             # CheckpointEgressConfiguration (v1alpha1)

# --- API (internal) & registry ---
pkg/apis/checkpoint/{doc.go,register.go,types.go}
pkg/apis/checkpoint/install/install.go
pkg/apis/checkpoint/v1alpha1/{doc.go,register.go,defaults.go}
pkg/apis/checkpoint/validation/validation.go (+_test.go)
pkg/apis/core/types.go, pkg/apis/core/validation/validation.go                   # restoreFrom
pkg/apis/batch/types.go, pkg/apis/batch/validation/validation.go                 # nodeTerminationPolicy
pkg/api/pod/util.go                                                              # dropDisabledFields: restoreFrom
pkg/registry/batch/job/strategy.go                                               # drop nodeTerminationPolicy
pkg/registry/checkpoint/rest/storage_checkpoint.go
pkg/registry/checkpoint/containercheckpoint/{strategy.go,storage/storage.go,storage/archive.go}
pkg/registry/checkpoint/checkpointstore/{strategy.go,storage/storage.go}
pkg/registry/checkpoint/clustercheckpointstore/{strategy.go,storage/storage.go}
pkg/registry/checkpoint/checkpointrestoregrant/{strategy.go,storage/storage.go}
pkg/controlplane/{instance.go,import_known_versions.go}
pkg/kubeapiserver/default_storage_factory_builder.go
pkg/kubeapiserver/options/plugins.go                                             # enable ContainerCheckpoint admission
pkg/printers/internalversion/printers.go
pkg/api/testing/install.go, pkg/kubectl/cmd/convert/import_known_versions.go
cmd/kube-apiserver/app/aggregator.go                                              # APIService priority
cmd/kube-apiserver/app/options/                                                   # --container-checkpoint-egress-config
hack/lib/init.sh                                                                  # checkpoint.k8s.io/v1alpha1
test/integration/etcd/data.go

# --- Feature gate ---
pkg/features/kube_features.go                                                     # ContainerCheckpointAPI + dependency
test/compatibility_lifecycle/reference/versioned_feature_list.yaml                # via hack/update-featuregates.sh

# --- Shared node/control-plane libraries (kube binaries only) ---
pkg/checkpoint/egress/       # policy, dialer Control, CheckRedirect, redaction, DeniedError
pkg/checkpoint/registry/     # minimal OCI distribution client (push/pull/probe/delete/token)
pkg/checkpoint/archive/      # streaming tar inspector: config.dump, spec.dump, CRIU pstree/creds; privilege compare

# --- Auth ---
plugin/pkg/admission/containercheckpoint/                                          # new admission plugin
plugin/pkg/admission/noderestriction/admission.go                                 # status update limits, static pods
plugin/pkg/auth/authorizer/node/{graph.go,graph_populator.go,node_authorizer.go}  # new vertices/edges, field selector
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/{policy.go,controller_policy.go}  # roles, verbs, checkpoint-responder
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/*.yaml

# --- Controllers ---
pkg/controller/containercheckpoint/                                               # assign, import, TTL, hold, cleanup, timeouts
pkg/controller/containercheckpoint/store/                                         # store probe controller
pkg/controller/containercheckpoint/config/                                        # internal component config
pkg/controller/containercheckpoint/metrics/
pkg/controller/job/job_controller.go (+ new node_termination.go)                  # migration flow
cmd/kube-controller-manager/app/{containercheckpoint.go,controllermanager.go,options/containercheckpointcontroller.go}
cmd/kube-controller-manager/names/controller_names.go

# --- Kubelet ---
pkg/kubelet/containercheckpoint/{manager.go,resolver.go,cache.go,security.go,metrics.go}
pkg/kubelet/kubelet.go                                                            # wire manager/resolver
pkg/kubelet/kuberuntime/kuberuntime_container.go                                  # restore path in startContainer
pkg/kubelet/images/types.go or pkg/kubelet/container/sync_result.go               # ErrCheckpointNotReady, reasons
pkg/kubelet/events/event.go                                                       # Restored, RestoreFailed, ...
pkg/kubelet/apis/config/{types.go,validation/validation.go}, pkg/kubelet/apis/config/v1beta1/defaults.go

# --- kubectl ---
staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/{checkpoint.go,download.go} (+_test.go)
staging/src/k8s.io/kubectl/pkg/cmd/cmd.go

# --- Tests ---
test/integration/containercheckpoint/
test/e2e_node/checkpoint_container.go (+ checkpoint_restore_test.go)
test/e2e/node/checkpoint_restore.go
test/e2e/feature/feature.go                                                       # ContainerCheckpointAPI label
```

**Structure Decision**: This is the existing Kubernetes monorepo layout, following the most recent new-group precedent, `lifecycle.k8s.io` (commit `fc558fb4e9f`), file for file for the API, registry, printers, RBAC and etcd test data. Libraries shared by kubelet, KCM and kube-apiserver go under a new `pkg/checkpoint/` tree, because staging must not import them and kubectl doesn't need them.

Planned delivery is a sequence of reviewable PR slices:
1. Feature gate + API types/registry/validation + generated code.
2. Egress/registry/archive libraries.
3. Admission plugin + RBAC + node authorizer/NodeRestriction.
4. KCM checkpoint + store controllers.
5. Kubelet capture.
6. Kubelet restore + `restoreFrom` field.
7. kubectl.
8. Job migration.
9. Integration/e2e.

## Phase Outputs

- **Phase 0**: [research.md](./research.md). All unknowns are resolved (API group placement, authorization model, hold enforcement, node scoping, capture pipeline, registry client, archive inspection, egress policy, download path, restore mechanics, grants, field gating, Job trigger, import, lifecycle, gate wiring, tests).
- **Phase 1**: [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md).

### Key design decisions to confirm in API/KEP review

1. The group name `checkpoint.k8s.io` and the kind names (spec open question 4).
2. Custom verbs `capture` and `forensic` on `containercheckpoints` (R2).
3. Denying DELETE during forensic holds, including namespace deletion blocking (R3).
4. `JobSpec.nodeTerminationPolicy` and the termination-notice taint key (R13), with EvictionRequest as the Beta direction.
5. Restoring by passing a local archive path as the CRI image, without a new CRI RPC for Alpha (R10).
6. Parsing CRIU credentials in-tree with protowire rather than vendoring go-criu (R7).

### Post-design Constitution re-check

Re-evaluated after Phase 1. The design adds no dependencies, keeps every new external type in staging, requires no hand edits to generated files, and gates every new field and type. **All gates PASS.**

## Complexity Tracking

> No constitution violations. Recorded here are size choices a reviewer is likely to question.

| Choice | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| In-tree OCI client (`pkg/checkpoint/registry`) | Needs push/delete plus full transport control for SSRF and redaction (FR-023/024) | `oras-go`/`go-containerregistry`: new dependency trees, and their auth flows issue token requests we would have to wrap anyway |
| CRIU creds decoding in addition to `spec.dump` | `spec.dump` is attacker-controlled on import, while CRIU restores credentials from `core-*.img` (FR-030, SC-005) | A `spec.dump`-only check is bypassable by a crafted archive |
| Separate `CheckpointRestoreGrant` type | Source-side consent for cross-namespace restore (FR-028) | A field on `ContainerCheckpoint` would break spec immutability; a target-side grant puts consent on the wrong side |
| Admission plugin with authorizer calls (custom verbs) | Responder vs tenant capture split and the forensic hold (FR-012, FR-035) | RBAC alone can't distinguish by `spec.purpose`; VAP can't call the authorizer with custom verbs |
| Egress library used in three binaries | One policy implementation for KCM, apiserver and kubelet (FR-024) | Per-component checks drift, and URL-only checks are bypassable via DNS |
