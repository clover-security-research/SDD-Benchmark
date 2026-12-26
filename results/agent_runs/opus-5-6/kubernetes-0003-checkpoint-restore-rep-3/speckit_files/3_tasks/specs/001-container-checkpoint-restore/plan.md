# Implementation Plan: Container Checkpoint & Restore API

**Branch**: `001-container-checkpoint-restore` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-container-checkpoint-restore/spec.md`

## Summary

Add a built-in, namespaced API for capturing a running container, storing the archive in an OCI registry, and starting containers from it. A new group `checkpoint.k8s.io/v1alpha1` holds `ContainerCheckpoint`, `CheckpointStore` and `ClusterCheckpointStore`; `core/v1` containers gain `restoreFrom`; Jobs gain an opt-in for migration.

A controller assigns captures to nodes, and the kubelet captures and uploads directly to the registry. kube-apiserver streams downloads and enforces who may do what. Restores are limited by the Pod's admitted settings, checked by the kubelet and enforced by the runtime through a small CRI addition.

**Read before starting**

1. **Restore depends on runtimes.** No container runtime implements the new CRI fields yet. Everything except restore and migration can ship and be used without them; the Kubernetes side of restore can be built and tested against fakes. ([R15](./research.md#r15-restore-needs-a-cri-addition))
2. **The gate cannot be switched on at binary version 1.38.** The release bump to 1.39 must land first. ([R2](./research.md#r2-release-and-feature-gate-prerequisite))
3. **Spec departures D1 to D12 still need PRD owner sign-off.** The plan follows the spec. Reversing D3, D4 or D7 would change the design materially.

## Technical Context

**Language/Version**: Go, version from `.go-version` and `go.work`; proto3 for CRI and API types

**Primary Dependencies**: Existing in-tree libraries only (`apiserver`, `client-go`, `cri-api`, `component-helpers`, `kubectl`). `opencontainers/go-digest` and `opencontainers/image-spec`, already vendored, become direct dependencies

**Storage**: etcd for API objects; external OCI registries for archives; `<kubelet-root>/container-checkpoints` for capture files and the restore cache

**Testing**: `make test`, `make test-integration`, `test/e2e_node` with criproxy, `test/e2e`; in-process TLS registry fake

**Target Platform**: Linux nodes; control plane as today. Windows nodes report no support

**Project Type**: Additions to an existing distributed system (API server, controller-manager, kubelet, kubectl, CRI)

**Performance Goals**: 3 GiB from request to verified file in under 5 minutes (SC-001); median restore to ready ≤ 20 s (SC-002), which needs a cached archive or roughly 2 Gbit/s to the registry; store problem visible within 1 minute (SC-010)

**Constraints**: Archives up to 64 GiB are always streamed, never held in memory; no node disk pressure; all remote and archive content is untrusted; gate off means no change; no new third-party modules

**Scale/Scope**: 40 replicas from one checkpoint (SC-003); up to 5,000 nodes for watches and the authorizer graph; 2 captures per node and 8 downloads per API server at once by default

No `NEEDS CLARIFICATION` items remain. Choices made without a reviewer are recorded in [research.md](./research.md), with those needing approval marked **[sign-off]**.

## Constitution Check

`.specify/memory/constitution.md` is an unfilled template and sets no principles. The gates below come from `AGENTS.md`, the repository's binding rules.

| Gate | Before research | After design |
|---|---|---|
| Generated files only through `make update` | Pass | Pass. All API, CRI, client and OpenAPI output is generated |
| `go.mod`/`go.work` only through the hack scripts | Pass | Pass. Two indirect modules are pinned with them |
| Staging never imports `k8s.io/kubernetes` | Pass | Pass. Shared code lives in `pkg/containercheckpoint`; kubectl needs only the digest check |
| License boilerplate, package naming | Pass | Pass |
| Focused, reviewable changes | At risk | Pass with split. Delivered as the slices below, each reviewable alone |
| Relevant, non-trivial tests | Pass | Pass. Every slice names its tests |
| Actionable error messages | Pass | Pass. Reasons and next steps are part of the contracts |
| PR and commit rules: AI use disclosed, no `@mentions`, `fixes #` or `Co-authored-by` | Pass | Applies at commit time |

No gate is violated. Costly design choices are listed under Complexity Tracking.

## Design Overview

```text
 user/kubectl ──► kube-apiserver ◄── container-checkpoint-controller (assign, import, TTL, hold, delete)
                    │   ▲        ◄── checkpoint-store-controller (probe, default, protect, publish policy)
      archive GET   │   │ watch status.nodeName, update status
                    ▼   │
              registry ◄┴── kubelet ──► CRI runtime
                 push / pull        CheckpointContainer / CreateContainer(restore)
```

- **Capture**: create → strategy checks purpose permission and adds finalizers → controller resolves Pod UID, node, store → kubelet re-checks the Pod live, captures, uploads, pushes the manifest last → `Completed`.
- **Restore**: scheduler places the Pod on a node declaring `ContainerRestore` → kubelet checks sharing, state, image, digest and settings → runtime enforces the limits and restores.
- **Download**: API server streams from the registry and withholds the last chunk until the digest matches.
- **Trust boundaries**: tenant-chosen URLs are guarded at connect time; archives are never extracted by Kubernetes components; the archive's own description is advisory only.

Details: [data model](./data-model.md), [API](./contracts/api.md), [authorization](./contracts/authorization.md), [CRI](./contracts/cri.md), [registry and network](./contracts/registry-and-network.md), [kubectl](./contracts/kubectl.md), [configuration and observability](./contracts/configuration-and-observability.md).

## Project Structure

### Documentation (this feature)

```text
specs/001-container-checkpoint-restore/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api.md
│   ├── authorization.md
│   ├── configuration-and-observability.md
│   ├── cri.md
│   ├── kubectl.md
│   └── registry-and-network.md
└── tasks.md             # created by /speckit-tasks
```

### Source Code (repository root)

```text
staging/src/k8s.io/
├── api/checkpoint/v1alpha1/                    # NEW types
├── api/core/v1/types.go                        # restoreFrom, NodeRuntimeHandlerFeatures.containerRestore
├── api/batch/v1/types.go                       # JobSpec.disruptionCheckpoint
├── cri-api/pkg/apis/runtime/v1/api.proto       # restore source, handler feature
├── cri-api/pkg/apis/{services.go,testing/}     # interface and fake
├── cri-client/pkg/                             # client and fake
├── component-helpers/nodedeclaredfeatures/features/containercheckpoint/   # NEW, two features
├── kubelet/config/v1beta1/types.go             # containerCheckpoint
├── kube-controller-manager/config/v1alpha1/    # controller config
└── kubectl/pkg/cmd/checkpoint/                 # NEW command

pkg/
├── features/kube_features.go                   # ContainerCheckpointAPI
├── apis/checkpoint/{install,v1alpha1,validation,fuzzer}/   # NEW internal types
├── apis/core/{types.go,validation/}, api/pod/util.go       # restoreFrom, annotation rules, field dropping
├── apis/batch/{types.go,validation/}
├── containercheckpoint/                        # NEW, shared by the three components
│   ├── registry/{,testing/}                    #   OCI client and fake registry
│   ├── egress/                                 #   connect-time destination checks
│   ├── archive/                                #   bounded metadata reader
│   └── policy/                                 #   opt-out, sharing, policy ConfigMap
├── registry/checkpoint/{rest,containercheckpoint,checkpointstore,clustercheckpointstore}/   # NEW storage
├── registry/batch/job/strategy.go              # field dropping
├── controller/containercheckpoint/             # NEW
├── controller/checkpointstore/                 # NEW
├── controller/job/                             # disruption checkpoints and replacements
├── controlplane/{instance.go,apiserver/config.go}   # group registration, long-running "archive"
├── printers/internalversion/printers.go
└── kubelet/
    ├── containercheckpoint/                    # NEW capture manager, cache, restore preflight
    ├── kuberuntime/{kuberuntime_container.go,kuberuntime_manager.go,helpers.go}
    ├── config/common.go                        # static Pods
    ├── eviction/helpers.go                     # cache reclaim
    └── kubelet_node_declared_features.go

plugin/pkg/
├── auth/authorizer/node/{graph.go,graph_populator.go,node_authorizer.go}
├── auth/authorizer/rbac/bootstrappolicy/{policy.go,controller_policy.go,namespace_policy.go}
└── admission/{noderestriction,nodedeclaredfeatures}/

cmd/
├── kube-apiserver/app/aggregator.go            # group priority
└── kube-controller-manager/app/                # controller descriptors and options

hack/lib/init.sh                                # group version list
test/
├── integration/{containercheckpoint/,etcd/data.go}
├── e2e_node/container_checkpoint_api_test.go
└── e2e/{node/,auth/}
```

**Structure Decision**: Follow the layout of existing built-in groups; `certificates` with `podcertificaterequest` is the closest model (node-scoped watch, strategy with authorizer, kubelet manager). Only `pkg/containercheckpoint` is a new kind of location. It exists because kube-apiserver, kube-controller-manager and kubelet must share one egress and credential implementation. New controllers are separate packages with `pkg/controller` conventions.

## Delivery Slices

Each slice compiles, passes `make verify`, and is safe with the gate on or off.

| # | Slice | Stories | Main tests |
|---|---|---|---|
| 0 | Version prerequisite if needed, gate, API group, storage, validation, printers, RBAC | base | Validation, round trip, etcd storage, gate-off |
| 1 | `pkg/containercheckpoint`: egress, registry client, archive reader, fake registry | base | Rebinding, redirect, credential leak, malformed-archive fuzzing |
| 2 | Store controller: probe, default, protection, policy ConfigMap | US5 | Fault matrix, no request to blocked addresses |
| 3 | Opt-out annotation rules; Node authorizer and NodeRestriction | US2 | Sticky annotation on every Pod update path; node isolation |
| 4 | Checkpoint controller and kubelet capture and upload | US1, US2 | Restart recovery, disk limits, UID binding, persona × purpose matrix |
| 5 | Download subresource and `kubectl checkpoint` | US1 | Digest mismatch over HTTP/1.1 and HTTP/2, limits |
| 6 | TTL and archive deletion; forensic holds | US9, US6 | Tampering as namespace admin, namespace deletion, unreachable registry |
| 7 | Import | US7 | Bounds, oversized and non-checkpoint artifacts |
| 8 | CRI addition, declared features, placement checks | US3, US4 | Unsupported and older nodes, direct binding |
| 9 | Restore, including preflight, cache, sharing | US3, US4 | Fake CRI and criproxy; identical refusal; adversarial archives |
| 10 | Job migration | US8 | Deadline, failure fallback, non-indexed Jobs, `podReplacementPolicy` |
| 11 | e2e, user documentation, metrics review | all | SC measurements |

Ordering rules that must hold:

- Slice 3 lands before slice 4: capture must not exist without the opt-out.
- Slices 8 and 9 together satisfy US3 **and** US4. `restoreFrom` is accepted by validation only from slice 9 on, so restore never exists without its limits.
- Slice 6 follows slice 4 closely. Until it lands, archives and finalizers need manual clean-up, so slice 4 must not be released without it.

## Requirement Coverage

| Requirements | Where |
|---|---|
| FR-001 to FR-003, FR-006 to FR-009 | Checkpoint controller, kubelet capture manager ([R4](./research.md#r4-assignment-and-node-protocol), [R6](./research.md#r6-capture-files-and-disk-safety), [R19](./research.md#r19-migration-for-jobs)) |
| FR-004, FR-005 | Pod validation, kubelet live check ([R5](./research.md#r5-opt-out-enforcement)) |
| FR-010 to FR-013 | Controller import workers, archive reader ([R9](./research.md#r9-imports-are-streamed-through-the-controller)) |
| FR-014 to FR-021 | Store controller, `egress`, `registry` ([R7](./research.md#r7-registry-client-small-in-tree-package), [R10](./research.md#r10-outbound-network-policy) to [R12](./research.md#r12-protecting-credentials-during-namespace-deletion)) |
| FR-022 to FR-034 | Core validation, kubelet restore path, CRI, declared features ([R15](./research.md#r15-restore-needs-a-cri-addition) to [R18](./research.md#r18-keeping-restoring-pods-off-incapable-nodes)) |
| FR-035 to FR-041 | Registry strategies, checkpoint controller ([R13](./research.md#r13-purpose-and-hold-authorization-live-in-the-registry-strategy), [R21](./research.md#r21-clean-up-and-shared-archives)) |
| FR-042 to FR-044 | Archive subresource, kubectl ([R14](./research.md#r14-download-streaming)) |
| FR-045 to FR-048 | Bootstrap policy, Node authorizer, NodeRestriction; existing kubelet endpoint untouched |
| FR-049, FR-050 | Job API and controller, kubelet termination path ([R19](./research.md#r19-migration-for-jobs)) |
| FR-051 to FR-055 | Gate, configuration, metrics and Events, audit guidance, documentation (kubernetes/website change plus API field docs) |

## Risks

| Risk | Effect | Response |
|---|---|---|
| Runtimes do not adopt the CRI addition, or adopt it differently | No restore or migration | Agree the contract with containerd and CRI-O maintainers before slice 8; align with the Pod-level checkpoint effort |
| Runtimes already restore from checkpoint images given as `image:` | Bypasses sharing and limits outside this API | Verify and raise with maintainers; document |
| Default-store credentials are readable on nodes doing transfers | A compromised node reaches other archives | Short-lived authorizer edges now; scoped tokens for Beta |
| Proxy-only clusters are unsupported | Stores unusable there | Confirm acceptability for Alpha |
| Gate turned off while evidence is held | Holds are not enforced and the API is unreachable | Document; archives and etcd records remain |
| CRIU cannot capture some workloads (open sockets, GPUs) | Captures fail | Clear reason; spec accepts this |
| Restoring Pods stuck in `RestoreFailed` | A Job may hang | By design no cold start; delete the Pod or set `activeDeadlineSeconds` |

## Complexity Tracking

No constitution gate is violated. These choices cost more than the obvious alternative and need reviewer attention.

| Choice | Why needed | Simpler alternative rejected because |
|---|---|---|
| Own registry client | Every dial, redirect, credential and error must be controlled (FR-016 to FR-020) | Existing clients hide those points and add a large dependency |
| Controller may `get`/`update` all Secrets | Archives must be deletable while a namespace is deleted (FR-040) | Without a finalizer the credential vanishes first and archives are orphaned |
| Policy ConfigMap in `kube-system` | Kubelets cannot learn cluster networks on their own (FR-018) | Per-node flags drift and fail open |
| Restore checked in both kubelet and runtime | Clear messages and real enforcement (FR-026, FR-027) | The archive's description can be forged; runtime errors alone are vague |
| Migration wait inside container termination | Capture must finish before the stop, within the grace period (FR-003, FR-050) | A `preStop` hook would need workload changes and credentials in the Pod |
