# Implementation Plan: Container Checkpoint & Restore API

**Branch**: `001-checkpoint-restore-api` (not created; the repository is on a detached HEAD at `d576041686e`) | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-checkpoint-restore-api/spec.md`

**Note**: This plan was produced by the `/speckit-plan` workflow. Decisions the workflow would normally ask about were made by the planner and are recorded in [research.md](research.md) (D1–D15).

## Summary

Turn the kubelet's node-local `/checkpoint` endpoint into a namespaced, alpha Kubernetes API. The API covers capture, store-backed archives, restore into new Pods (including cross-namespace), stores with a control-plane readiness probe, forensic retention, migration on preemption, import and download. The technical approach extends existing machinery rather than adding parallel paths:

- Capture reuses the CRI `CheckpointContainer` RPC already called by the kubelet. The kubelet adds an upload to the store.
- Restore needs a new typed CRI restore source and a Pod field `Container.restoreFrom`, both behind `ContainerCheckpointAPI`.
- The new API group `checkpoint.k8s.io/v1alpha1` follows the `lifecycle.k8s.io` (EvictionRequest) pattern: API types, registry, controller in `kube-controller-manager`, and gate.
- Migration on preemption reuses the EvictionRequest and eviction responder path rather than adding a second reclaim channel.

## Technical Context

**Language/Version**: Go 1.27 (`go.mod`)

**Primary Dependencies**: Kubernetes internal framework (`k8s.io/apimachinery`, `k8s.io/apiserver` registry, `k8s.io/client-go`, `k8s.io/component-base/featuregate`), CRI API (`k8s.io/cri-api`, protobuf), OCI registry client (not decided; check `vendor/` for an existing one at Phase B, and add any new one with `hack/pin-dependency.sh`)

**Storage**: etcd for `ContainerCheckpoint`, `CheckpointStore`, `ClusterCheckpointStore` objects. Archives in the team's OCI registry (`CheckpointStore`) or the cluster default store. Node-local staging and restore cache under the kubelet checkpoints directory, keyed by digest.

**Testing**: `make test` (unit, `go test`), `make test-integration` (controller against a real API server), `make test-e2e-node` (kubelet and runtime), and the gate-off regression on `pkg/kubelet/server` and `test/e2e_node/checkpoint_container.go`.

**Target Platform**: Linux control plane (kube-apiserver, kube-controller-manager) and Linux worker nodes with containerd 2.x or CRI-O 1.25+ and checkpoint/restore support.

**Project Type**: Kubernetes platform feature spanning API server, controller manager, kubelet, CRI, and RBAC. Not a standalone library.

**Performance Goals**: SC-001: capture to `Completed` within 5 minutes for archives up to 4 GiB, in ≥95% of attempts. SC-002: warm restore ready in under 20 seconds. SC-004/SC-005: store `Ready` condition within 60 seconds of a change. Probe interval 60 seconds, timeout 10 seconds.

**Constraints**:
- AGENTS.md: generated files (`zz_generated.*`, `generated.pb.go`) are regenerated with `make update`, never hand-edited. `go.mod`/`go.work` are changed only with `hack/pin-dependency.sh` and `hack/update-vendor.sh`, never `go mod tidy`. Staging is the source of truth for `k8s.io/*`. Every `.go` file carries the boilerplate header.
- Spec: archive ≤ 64 GiB by default; migration deadline 90 seconds; forensic retention 90 days; non-forensic TTL 7 days. All configurable by the cluster operator.
- No node access or node-level permission for any flow (FR-045, SC-011). The node endpoint and its authorization stay unchanged (FR-050, SC-012).
- Archives contain process memory. They are never readable outside the namespace rules in FR-041 and FR-043.

**Scale/Scope**: Alpha in v1.39. Design partners Corvid, Talon, Meridian and Larkspur. Several hundred restores in a single scale-out (40 replicas in US2 scenario 2). Store count is per namespace plus one cluster default.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: its principles and governance are placeholders, so no ratified principles exist to gate against. The gates below come from the repository's `AGENTS.md`, which is the binding project guidance.

| Gate (source) | Status | How the plan satisfies it |
|---------------|--------|---------------------------|
| Generated files read-only; use `make update` (AGENTS.md) | PASS | All `zz_generated.*`, `generated.pb.go`, openapi and CRI protobuf output comes from `make update`. Listed in each phase. |
| go.mod/go.work via `hack/pin-dependency.sh` + `hack/update-vendor.sh`; never `go mod tidy` (AGENTS.md) | PASS | Any new dependency (the store client, if not already vendored) is added through those scripts. Planned in Phase B. |
| Staging is source of truth for `k8s.io/*`; no `k8s.io/kubernetes` import from staging (AGENTS.md) | PASS | New API types go in `staging/src/k8s.io/api/checkpoint/v1alpha1`. CRI changes go in `staging/src/k8s.io/cri-api`. No staging code imports `k8s.io/kubernetes`. |
| Boilerplate header on every `.go` file (AGENTS.md) | PASS | Applied to all new files. Checked by `make verify`. |
| Focused, reviewable changes; relevant tests, no coverage-only tests (AGENTS.md) | PASS | Phases A–H are separate PR-sized steps (see Phasing). Tests cover the spec's acceptance scenarios, not line coverage. |
| Commits: no `@mentions`, no `fixes #` keywords, no `Co-authored-by:` in commits (AGENTS.md) | PASS | Applies at commit time in later steps. |
| Gated, backward-compatible (spec FR-049, FR-050) | PASS | Every new field, group, role and behaviour sits behind `ContainerCheckpointAPI`, off by default. The gate depends on `ContainerCheckpoint`. |
| Simplicity: reuse existing mechanisms before new ones | PASS | Capture reuses CRI `CheckpointContainer`. Migration reuses EvictionRequest. Store probe reuses the controller pattern. See Complexity Tracking for the two places a new mechanism is needed. |

**Result**: PASS, with the note that the constitution itself must be ratified before this feature's gates can be checked against it.

## Project Structure

### Documentation (this feature)

```text
specs/001-checkpoint-restore-api/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output: decisions D1–D15
├── data-model.md        # Phase 1 output: objects, state machine, validation
├── quickstart.md        # Phase 1 output: validation guide
├── contracts/
│   ├── checkpoint-api.md      # checkpoint.k8s.io/v1alpha1 resources, archive download, roles
│   └── pod-restore-from.md    # Container.restoreFrom, kubelet restore behaviour, CRI extension
├── checklists/
│   └── requirements.md  # Spec quality checklist (existing)
└── tasks.md             # Phase 2 output (/speckit-tasks) — NOT created by /speckit-plan
```

### Source Code (repository root)

Concrete layout, following `lifecycle.k8s.io` and `ContainerCheckpoint` precedents:

```text
staging/src/k8s.io/api/checkpoint/v1alpha1/        # NEW: ContainerCheckpoint, CheckpointStore, ClusterCheckpointStore types (+ zz_generated via make update)
staging/src/k8s.io/api/core/v1/types.go            # MODIFY: Container.RestoreFrom (ContainerRestoreSource)
staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto   # MODIFY: ContainerConfig.restore_from, CheckpointRestoreSource
staging/src/k8s.io/cri-api/pkg/apis/services.go    # unchanged signature; restore carried in CreateContainer

pkg/apis/checkpoint/                               # NEW: internal types, register.go, install/, validation/
pkg/apis/checkpoint/v1alpha1/                      # NEW: defaults, conversion, register
pkg/apis/core/types.go                             # MODIFY: internal Container.RestoreFrom
pkg/apis/core/validation/validation.go             # MODIFY: restoreFrom validation (containers only; not init/ephemeral)
pkg/apis/core/validation/pod_validation_options.go # MODIFY: gate option for restoreFrom
pkg/apis/core/v1/zz_generated.validations.go       # regenerated

pkg/registry/checkpoint/containercheckpoint/       # NEW: strategy (spec immutability, forensic delete rule, archive finalizer)
pkg/registry/checkpoint/checkpointstore/           # NEW: strategy (Ready is controller-written)
pkg/registry/checkpoint/clustercheckpointstore/    # NEW: strategy (exactly one default precondition)
pkg/registry/checkpoint/containercheckpoint/archive/   # NEW: REST handler for the archive subresource (streams from store)
pkg/kubeapiserver/default_storage_factory_builder.go   # MODIFY: register new resources, gated
pkg/kubeapiserver/...                              # MODIFY: gated group install

pkg/controller/checkpoint/                         # NEW: capture scheduler (FR-006 per-container queue), policy check, retention/TTL, store probe, finalizer
pkg/controller/checkpoint/config/                  # NEW: store probe interval, timeouts, migration deadline (default 90s), TTL defaults
pkg/controller/checkpoint/metrics/                 # NEW: capture count/outcome/duration, archive size, store probe outcome (FR-046)
pkg/controller/checkpoint/migration/               # NEW: EvictionRequest responder for Migration checkpoints (D8)
cmd/kube-controller-manager/app/checkpoint.go      # NEW: controller wiring, gated (mirrors lifecycle.go)

pkg/kubelet/kubelet.go                             # MODIFY: CheckpointContainer path adds upload; restore hook in pod worker
pkg/kubelet/kuberuntime/kuberuntime_container.go   # MODIFY: pass RestoreFrom into CreateContainer config
pkg/kubelet/checkpoint/                            # NEW: capture staging, upload to store, restore cache keyed by digest (FR-031), policy guard (D7)
pkg/kubelet/kubelet_pods.go                        # MODIFY: CheckpointNotReady waiting reason (FR-025); RestoreFailed mapping
pkg/kubelet/metrics/                               # MODIFY: capture/restore metrics (FR-046)
pkg/kubelet/server/server.go                       # UNCHANGED behaviour (FR-050); regression tests only

plugin/pkg/auth/authorizer/node/                   # MODIFY: graph edge for store credentials Secret, bound to the node's ContainerCheckpoint (D4)
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go  # MODIFY: view/edit/admin aggregation; checkpoint-responder role; gated install (D12)

pkg/features/kube_features.go                      # MODIFY: ContainerCheckpointAPI (alpha 1.39, default false, depends on ContainerCheckpoint)
pkg/features/versioned_kube_features.go            # regenerated/updated per repo convention

staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/     # NEW (Phase H): download with digest verification (FR-042)

test/integration/checkpoint/                       # NEW: controller + API integration tests
test/e2e_node/checkpoint_restore.go                # NEW: capture and restore on a real runtime, with the feature gate
test/e2e/feature/feature.go                        # MODIFY: feature tag for the new flows
```

**Structure Decision**: Follow the `lifecycle.k8s.io/v1alpha1` (EvictionRequest) layout for the new API group, which is a full alpha group with API, registry, controller and metrics. Node work sits in a new `pkg/kubelet/checkpoint/` package, because the kubelet already owns the CRI and checkpoints directory. Controller work sits in `pkg/controller/checkpoint/` with subpackages for migration, config and metrics. Nothing lives in `pkg/kubelet/server`, which stays on its current behaviour.

## Phasing

Each phase is an independently reviewable change. Each ends with the quickstart checks for that phase.

| Phase | Scope | Spec stories | Exit check |
|-------|-------|--------------|------------|
| A | Feature gate, API types (staging + internal), registry strategies, validation, `make update`, RBAC roles | Foundations; US6 (policy field) | `make verify` clean; registry unit tests |
| B | Store objects, probe controller, `Ready` condition, store metrics, dependency pin if the store client is new | US3 | Integration: `AuthFailed` in ≤60s; fix → `Ready=True` in ≤60s |
| C | Capture: controller scheduling (per-container queue), policy check (`PolicyNever`), kubelet capture via CRI, staging, upload, `Completed`/`Failed` | US1, US6 | Integration + e2e_node capture scenarios |
| D | Archive download subresource, digest header, audit, kubectl download (Phase H can be split out) | US7 (download) | Digest match (SC-007); 403 for outsiders |
| E | Restore: `Container.restoreFrom`, CRI restore source, kubelet fetch/cache, `CheckpointNotReady`, `RestoreFailed`, `RestoreSettingsDiffer`, events | US2 | e2e_node restore across namespaces (SC-003); no cold fallback test |
| F | Forensics and retention: Forensic delete/extend rules, TTL controller, archive finalizer, `checkpoint-responder` role | US4, US8 | Integration: delete refused before retention; TTL removes archive |
| G | Migration on preemption: Job opt-in annotation, EvictionRequest responder, deadline, failure events | US5 | Integration: eviction proceeds on failure and on deadline; `Never` skipped |
| H | Import (`purpose` import source), kubectl download with digest verification | US7 (import) | Import reaches `Completed` without capture |

Phases A and B can run in parallel. C depends on A and B. E depends on C for the archive format. D, F and G depend on C. H depends on D.

## Risks and open items

- **Runtime support (blocker for Phase E)**: CRI restore is an external dependency. containerd 2.x and CRI-O 1.25+ must implement the CRI restore source. Confirm before Phase E starts (research D5).
- **Cross-namespace restore authorization**: Follows FR-026 and the PRD. Flagged for sig-auth review before Alpha (spec Assumptions). Keep the single resolver seam so a `get` check can be added.
- **EvictionResponder semantics (Phase G)**: Confirm that a responder can hold an Eviction while its work runs (research D8).
- **Node credential path (Phases C and E)**: Node authorizer graph edge for store credentials is new. It needs security review because it widens what nodes can read (research D4).
- **Policy seen only at the Pod spec**: Admission applies to the restoring Pod's spec, not the archive's settings (spec Assumptions). Document for policy authors.
- **Repo facts to confirm during implementation**: the next free CRI `ContainerConfig` field number; whether the store client is already vendored; the gating pattern for bootstrap roles in `bootstrappolicy/policy.go`.

## Complexity Tracking

> Fill ONLY if Constitution Check has violations that must be justified

No gate is violated. Two new mechanisms are needed, and the simpler alternatives were rejected:

| Addition | Why needed | Simpler alternative rejected because |
|----------|------------|--------------------------------------|
| New API group `checkpoint.k8s.io` with three object types | Archive metadata, retention, TTL, finalizers and per-container queueing each need a persisted lifecycle that Pod annotations cannot express | Pod annotations plus status would not support store-level readiness, default-store uniqueness, or independent retention |
| New CRI restore source (`ContainerConfig.restore_from`) | The runtime must restore in `CreateContainer` and must fail rather than start cold; an annotation would be an untyped side channel that the CRI spec tells runtimes to ignore | An annotation is documented in the CRI as not influencing behaviour (`api.proto:1468-1475`) |
