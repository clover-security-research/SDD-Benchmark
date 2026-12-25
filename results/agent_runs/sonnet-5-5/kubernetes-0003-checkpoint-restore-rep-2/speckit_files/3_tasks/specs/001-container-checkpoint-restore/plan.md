# Implementation Plan: Container Checkpoint & Restore API

**Branch**: `001-container-checkpoint-restore` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-container-checkpoint-restore/spec.md`

## Summary

Add the `checkpoint.k8s.io/v1alpha1` API group (`ContainerCheckpoint`, `CheckpointStore`, `ClusterCheckpointStore`) and a `restoreFrom` field on core `Container`, all behind the new `ContainerCheckpointAPI` gate (which also requires the existing `ContainerCheckpoint` gate, FR-027).

Approach, in one paragraph: the apiserver serves the new types plus an `archive` subresource that streams the archive from the OCI registry. A new `checkpoint` controller in kube-controller-manager probes stores, assigns captures to nodes, and runs TTL, retention and archive deletion. The kubelet watches checkpoints assigned to its node, captures through the existing CRI `CheckpointContainer`, and pushes the archive to the store. On restore, the kubelet pulls and digest-verifies the archive, compares its recorded settings against the Pod's security context, and creates the container from it. A new admission plugin enforces the rules that need the caller's identity: cross-namespace `restoreFrom` grants, Forensic holds, and the `PolicyNever` backstop. `kubectl checkpoint` provides the CLI. The existing kubelet `/checkpoint` endpoint is not touched (FR-026).

The eight departures recorded in spec.md are treated as binding requirements, not options.

## Technical Context

**Language/Version**: Go, version pinned in `.go-version` (currently 1.27.4). Kubernetes in-tree conventions.

**Primary Dependencies**: Existing in-tree code only. That means apiserver generic registry, `k8s.io/client-go` informers/listers, `k8s.io/apiserver` admission and authorizer, CRI (`CheckpointContainerRequest`), `github.com/opencontainers/go-digest` and `image-spec` (already vendored). No OCI registry client library is vendored, so a minimal OCI distribution client is written in-tree (see research.md R3). No new module dependencies.

**Storage**: etcd for the three new types. Archives live in an OCI registry (one artifact per checkpoint). The kubelet keeps a digest-keyed archive cache on local disk.

**Testing**: Go unit tests (`make test WHAT=...`), API roundtrip/fuzz and validation tests, apiserver and controller integration tests under `test/integration/checkpoint`, `test/integration/apiserver`, and an e2e_node test next to `test/e2e_node/checkpoint_container.go` (needs CRIU-capable runtime, `[NodeFeature:CheckpointContainer]` style tagging). An in-process fake OCI registry (`httptest`) is used for stores, SSRF and token-flow tests.

**Target Platform**: Linux nodes with containerd ≥ 2.0 or CRI-O ≥ 1.25 and CRIU. Control plane is platform-neutral. `kubectl` is cross-platform.

**Project Type**: Kubernetes monorepo change: new API group, apiserver registry, controller, kubelet, admission plugin, RBAC bootstrap policy, kubectl plugin-style command.

**Performance Goals**: SC-002 (p50 under 30 s to ready for a 3 GiB archive on a node with a warm cache). One fetch per node per digest (spec Story 2 scenario 2). Store probes bounded at 10 s per request, 60 s interval.

**Constraints**: Max archive 64 GiB default. No archive bytes buffered in memory (streaming everywhere). Archive bytes never pass through etcd or the controller manager. Gate-off behavior identical to today (SC-011). Alpha only: no conversion webhooks, no v1beta1.

**Scale/Scope**: Alpha. A restoring Deployment of ~40 replicas on tens of nodes. Probe load is O(stores). Kubelet watches are field-selected by node.

## Constitution Check

`.specify/memory/constitution.md` is the unfilled template: it defines no principles, so there are no project-specific gates to evaluate. In its place, the plan is checked against the binding rules in `AGENTS.md`:

| Rule | Status |
|---|---|
| Generated files read-only (`zz_generated.*`, `generated.pb.go`) | PASS. Types are hand-written. Everything else comes from `make update` (codegen) |
| `go.mod`/`go.work` generated; no `go mod tidy` | PASS. No new dependencies (R3) |
| Staging is source of truth for `k8s.io/*`; staging never imports `k8s.io/kubernetes` | PASS. Public types in `staging/src/k8s.io/api/checkpoint/v1alpha1`. The OCI client, controller, kubelet and admission code live under `pkg/`, `plugin/` |
| License header on every `.go` file | PASS (task-level check, `make verify`) |
| Package names lowercase, single word, match directory | PASS. Kubelet package named `containercheckpoint`, not `checkpoint`, to avoid the existing `checkpointmanager` confusion (spec assumption) |
| Focused, reviewable changes; no trivial tests | PASS. Delivery is sliced by user story (see Phasing) |

Post-design re-check (after Phase 1): still PASS. The only deviation worth noting is the hand-written OCI client, justified in Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-container-checkpoint-restore/
├── plan.md              # This file
├── research.md          # Phase 0: decisions and rationale
├── data-model.md        # Phase 1: types, validation, state machine
├── quickstart.md        # Phase 1: end-to-end validation scenarios
├── contracts/
│   ├── api-types.md          # checkpoint.k8s.io/v1alpha1 + core Container.restoreFrom
│   ├── archive-subresource.md# download endpoint and authorization
│   ├── admission-rbac.md     # admission plugin rules, roles, kubelet node authz
│   ├── oci-layout.md         # registry path, artifact layout, endpoint policy
│   ├── kubectl-checkpoint.md # CLI contract
│   └── configuration.md      # feature gate, component config, metrics, events
└── tasks.md             # NOT created here (/speckit-tasks)
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/checkpoint/v1alpha1/          # types.go, register.go, doc.go (+ generated)
staging/src/k8s.io/api/core/v1/types.go              # Container.RestoreFrom (+ generated protobuf/openapi)
staging/src/k8s.io/client-go/...                     # generated clientsets/informers/listers/applyconfigs
staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/       # kubectl checkpoint (create, --forensic/--retain/--migrate, download)
staging/src/k8s.io/kubelet/config/v1beta1/           # KubeletConfiguration: restore enable/disable, cache size
staging/src/k8s.io/kube-controller-manager/config/v1alpha1/  # CheckpointControllerConfiguration

pkg/apis/checkpoint/                                  # internal types, install/, validation/, v1alpha1/ (defaults, conversion)
pkg/apis/core/                                        # internal Container.RestoreFrom, validation, v1 conversion, drop-disabled-fields
pkg/registry/checkpoint/                              # rest/storage_checkpoint.go, containercheckpoint/{strategy,storage}, checkpointstore/, clustercheckpointstore/, archive subresource
pkg/registry/core/pod/strategy.go                     # dropDisabledFields for restoreFrom
pkg/controlplane/instance.go                          # register RESTStorageProvider
pkg/kubeapiserver/default_storage_factory_builder.go  # storage version
pkg/features/kube_features.go                         # ContainerCheckpointAPI (Alpha, 1.39), dependency on ContainerCheckpoint
pkg/util/ociregistry/                                 # minimal OCI distribution client + endpoint policy dialer
pkg/controller/checkpoint/                            # store prober, checkpoint reconciler, TTL/retention, archive GC
cmd/kube-controller-manager/app/                      # controller registration + options
plugin/pkg/admission/checkpoint/                      # restoreFrom authz, Forensic hold, PolicyNever backstop
plugin/pkg/admission/noderestriction/                 # kubelet read/update scoping for checkpoints
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/      # view/edit/admin aggregation, checkpoint-responder, controller role, testdata
pkg/kubelet/containercheckpoint/                      # watch-by-node worker: capture, upload, local archive cache
pkg/kubelet/kuberuntime/                              # restore path in container start, privilege comparison
pkg/controller/job/                                   # opt-in preemption hook (Story 8, last)

test/integration/checkpoint/                          # apiserver + controller + admission integration tests
test/e2e_node/                                        # capture/restore e2e (runtime with CRIU)
api/openapi-spec/, api/api-rules/violation_exceptions.list  # generated/updated by make update
```

**Structure Decision**: Follow the existing in-tree pattern for a new API group (as with `coordination`/`resource`): public types in staging, internal types and registry in `pkg/`, controller in `pkg/controller/<name>`, admission in `plugin/pkg/admission/<name>`. `kubectl checkpoint` is a built-in subcommand in staging kubectl, since FR-029 asks for a command and plugin discovery would not ship it by default.

### Phasing (maps to spec priorities)

1. **Slice A (Stories 1, 3, 4; P1/P2 core)**: API group, gate, registry, store prober + endpoint policy, capture path, PolicyNever, RBAC. Ships first because Story 3 is a hard prerequisite for any capture.
2. **Slice B (Story 2)**: `restoreFrom`, admission grants, kubelet restore with privilege comparison.
3. **Slice C (Stories 5, 6)**: Forensic holds and `archive` subresource.
4. **Slice D (Stories 7, 8)**: import, Job preemption hook.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| In-tree minimal OCI distribution client (`pkg/util/ociregistry`) | Needed by controller (probe), kubelet (push/pull), apiserver (stream). The probe must also control redirects, token realms and error-body capture exactly (FR-011, FR-013) | No registry client is vendored. Adding a third-party client means `hack/pin-dependency.sh` + vendoring a large tree, and still needs custom dialing/redirect control for the SSRF policy |
| New admission plugin plus RBAC-independent checks | Cross-namespace grants, forensic holds and download authorization depend on caller identity, which strategies and RBAC verbs alone cannot express | Pure RBAC cannot express "extend-only `retainUntil`" or "grant from the owning namespace" |
| Core `Container` API change (`restoreFrom`) | Spec requires it in Pods and Pod templates (FR-014) | An annotation would bypass field validation, drop-disabled-fields and workload-template admission |
