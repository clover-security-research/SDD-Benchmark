# Implementation Plan: Container Checkpoint & Restore API

**Branch**: `001-container-checkpoint-restore` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-container-checkpoint-restore/spec.md`

## Summary

Add a built-in alpha API group, `checkpoint.k8s.io/v1alpha1`, that lets namespace users capture a running container,
keep the archive in an OCI registry, and restore it into a new Pod.

- **Control plane**: controllers assign captures, probe stores, import, expire and delete archives. The API server
  streams downloads.
- **Node**: the kubelet captures through the existing CRI call and uploads directly to the registry. It restores by a
  new CRI call, `RestoreContainer`, falling back to the legacy image-path mechanism.
- **Enforcement**: the node authorizer decides which node may read which checkpoint. A kubelet preflight ensures an
  archive never exceeds the restoring Pod's own settings. Admission protects purposes, sharing and forensic holds.

Three findings shaped the design ([research.md](./research.md)):

1. containerd removed "restore by passing an archive as the image" from `main` in July 2026. The feature needs a new CRI
   call to have a future there (R1).
2. Process privileges are restored from the CRIU images, not from the archive's spec file. Comparing only the spec file
   would let a forged archive bypass the check (R2).
3. An evicted Pod gets SIGTERM before anyone could capture it. Job checkpointing needs a bounded hold in the kubelet's
   termination path (R13).

## Technical Context

**Language/Version**: Go, at the version pinned by the repository; protobuf for the CRI

**Primary Dependencies**: `k8s.io/apiserver`, `client-go`, `cri-api`, `component-helpers/nodedeclaredfeatures`,
`google.golang.org/protobuf/encoding/protowire` (vendored). No new modules (R8).

**Storage**: etcd for objects; OCI registry for archives; node-local disk for captures and a bounded cache

**Testing**: Go unit tests, declarative validation tests, `test/integration` with a fake registry, `test/e2e` and
`test/e2e_node` with real runtimes

**Target Platform**: Linux nodes. The code must build on all platforms; non-Linux kubelets report the feature as
unsupported.

**Project Type**: Kubernetes monorepo: API, controllers, kubelet, CRI, CLI

**Performance Goals**: 4 GiB capture under 5 min median (SC-001); cached restore under 20 s median (SC-002); store status
within 60 s (SC-007)

**Constraints**: no behaviour change with the gate off (SC-012); archives are untrusted and up to 64 GiB, so they are
always streamed and never held in memory; existing kubelet endpoint unchanged (FR-051)

**Scale/Scope**: 3 new kinds, 2 changed kinds, 2 controllers, 1 admission plugin, 1 CRI RPC, 1 kubectl command; 40
replicas from one checkpoint

No NEEDS CLARIFICATION remains. Items needing outside agreement are in
[research.md, Open items](./research.md#open-items).

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template and defines no principles. The gates below come from
`AGENTS.md`, the binding project rules.

| Gate | Before research | After design |
|---|---|---|
| Generated files only through `make update` | Pass | Pass. Generated output goes in separate commits. |
| No manual `go.mod` change, no `go mod tidy` | Pass | Pass. No dependency changes. |
| `staging/` never imports `k8s.io/kubernetes` | Pass | Pass. API, CRI, node feature and kubectl code are self-contained in staging; shared code in `pkg/checkpoint` is used only from `pkg/`, `cmd/`, `plugin/`. |
| License header on every `.go` file | Pass | Pass |
| Focused, reviewable changes | **At risk**: large feature | Pass with the PR sequence below |
| Meaningful tests, none for coverage alone | Pass | Pass. See [Testing](#testing). |
| Specific, actionable errors | Pass | Pass. Reasons are enumerated in the data model. |
| Single-word lowercase package names matching the directory | Pass | Pass. `containercheckpoint` follows existing names such as `podcertificaterequest`. |

One deliberate departure from Kubernetes *convention*, not from `AGENTS.md`, is in Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-container-checkpoint-restore/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api.md               # Kubernetes API
│   ├── control-plane.md     # RBAC, admission, node authorizer, flags, destination policy
│   ├── node.md              # Kubelet configuration, capture, restore, preflight
│   ├── cri.md               # RestoreContainer and legacy fallback
│   ├── cli.md               # kubectl checkpoint
│   └── observability.md     # Metrics, events, audit
└── tasks.md                 # created by /speckit-tasks
```

### Source Code (repository root)

```text
staging/src/k8s.io/
├── api/checkpoint/v1alpha1/                    # NEW types
├── api/core/v1/types.go                        # Container.restoreFrom
├── api/batch/v1/types.go                       # Job.spec.checkpointOnDisruption
├── cri-api/pkg/apis/{runtime/v1/api.proto,services.go,testing/}
├── cri-client/pkg/
├── component-helpers/nodedeclaredfeatures/
│   ├── features/containercheckpoint/           # NEW
│   └── types/                                  # StaticConfiguration field
├── kubelet/config/v1beta1/types.go             # checkpointRestore
└── kubectl/pkg/cmd/checkpoint/                 # NEW command

pkg/
├── features/kube_features.go                   # ContainerCheckpointAPI
├── apis/checkpoint/{install,v1alpha1,validation,fuzzer}/   # NEW internal group
├── apis/core/, apis/batch/, api/pod/           # field, annotation immutability, gate handling
├── checkpoint/                                 # NEW, shared by apiserver, controllers, kubelet
│   ├── registry/                               # OCI client, token exchange, redaction
│   ├── destination/                            # policy format and guarded dialer
│   └── archive/                                # streaming inspector, CRIU decoder, summary
├── registry/checkpoint/
│   ├── containercheckpoint/                    # strategy, storage, archive subresource
│   ├── checkpointstore/
│   ├── clustercheckpointstore/
│   └── rest/
├── registry/core/pod/                          # strategies and binding path
├── controlplane/{instance.go,apiserver/config.go}   # group, long-running subresource, download limit
├── kubeapiserver/options/plugins.go
├── controller/containercheckpoint/{config,metrics}/  # NEW: assignment, import, TTL, hold, deletion
├── controller/checkpointstore/{config,metrics}/      # NEW: probes, policy publication
├── controller/job/                             # opt-in and replacement
├── kubelet/checkpoint/                         # NEW: capture manager, restore manager, cache, preflight
├── kubelet/kuberuntime/                        # startContainer, killContainer
├── kubelet/{kubelet.go,events/,metrics/,eviction/,apis/config/}
└── printers/internalversion/

plugin/pkg/
├── admission/containercheckpoint/              # NEW
├── admission/{nodedeclaredfeatures,noderestriction}/
└── auth/authorizer/{node,rbac/bootstrappolicy}/

cmd/kube-controller-manager/{app,names}/        # controller registration and flags
cmd/kube-apiserver/app/options/                 # download limit flag

test/
├── integration/containercheckpoint/            # NEW, with a fake OCI registry
├── declarative_validation/checkpoint/          # NEW
├── e2e/node/, e2e/auth/, e2e/apps/             # user-level flows
└── e2e_node/container_checkpoint_api_test.go   # NEW, real capture and restore
```

**Structure Decision**: follow the layout of existing built-in groups. `pkg/checkpoint` holds the security-sensitive code
that three components must share, so there is one implementation of destination checks and one archive parser.
`pkg/kubelet/checkpoint` is new and unrelated to the existing `pkg/kubelet/checkpointmanager`, which stores kubelet
state; its package documentation must say so.

## Design Overview

**Capture**: a user creates a checkpoint, and admission checks the purpose. The controller resolves the Pod and store and
assigns the node. The kubelet re-reads the Pod, checks the policy, captures, inspects, uploads, verifies and reports.
For `Migration` it then terminates the Pod. ([node.md](./contracts/node.md#capture-sequence))

**Restore**: the scheduler picks a node that declares support. Before every start the kubelet re-reads the checkpoint, so
sharing and revocation apply even to cached archives. It fetches the archive, runs the preflight and calls the runtime.
([node.md](./contracts/node.md#restore-sequence))

**Isolation**

| Threat | Control | Requirement |
|---|---|---|
| Restore from an unshared namespace | Node authorizer grant edges, kubelet recheck | FR-026, FR-027 |
| Forged archive gaining privilege | Preflight on spec *and* CRIU images; runtime obligations | FR-028, SC-005 |
| Bypassing opt-out | Live read on the node; annotation locked on all write paths, including binding | FR-005 to FR-007 |
| Using a store to reach internal services | Check on the connected address, every hop | FR-020 |
| Reading another tenant's archives | Area-scoped client; references validated on every use | FR-013, FR-024 |
| Destroying evidence | Admission rejects delete, shorten and hold removal | FR-038 |
| Silent cold start | New RPC, declared feature, bind-time check, ungated kubelet refusal | FR-032 |

## Delivery Sequence

Each step is one or more reviewable PRs, inert while the gate is off. Generated code is a separate commit.

| Step | Content | Depends on | Stories |
|---|---|---|---|
| 0 | KEP-2008 update, API review, agreement on CRI and open items; tree at 1.39 | none | all |
| 1 | Gate, API group, storage, validation, roles, printers | 0 | all |
| 2 | `pkg/checkpoint`: destination guard, registry client, archive inspector, with fuzz tests | none | all |
| 3 | Policy annotation locking | 1 | US2 |
| 4 | Store controllers and policy publication | 1, 2 | US4 (probe), prerequisite for US1 |
| 5 | Node authorizer, NodeRestriction, admission plugin | 1 | US1, US3, US5 |
| 6 | Checkpoint controller and kubelet capture | 2-5 | **US1, US2** |
| 7 | Download subresource, `kubectl checkpoint` | 6 | **US1 complete** |
| 8 | CRI `RestoreContainer` | 0 | US3 |
| 9 | `restoreFrom`, declared feature, bind-time check, preflight, cache | 5, 6, 8 | **US3** |
| 10 | Forensic retention, TTL, archive deletion | 6 | **US5** |
| 11 | `Migration` stop, termination hold, Job opt-in | 6, 9 | **US6** |
| 12 | Import | 2, 4, 6 | **US7** |
| 13 | E2E jobs, metrics review, documentation | all | all |

Two ordering rules are not negotiable: capture (6) never merges before the opt-out (3), and `restoreFrom` never becomes
settable before the preflight and cold-start protection are in the same release.

## Requirement Traceability

| Requirements | Designed in | Step |
|---|---|---|
| FR-001 to FR-010 capture, policy, limits | [node.md](./contracts/node.md#capture-sequence), [data-model.md](./data-model.md#state-machine), R12 | 3, 6 |
| FR-011 to FR-015 import, untrusted archives | R8, [data-model.md](./data-model.md#containercheckpoint-namespaced). The import controller streams the whole archive to verify it and stores nothing locally. | 2, 12 |
| FR-016 to FR-024 stores, credentials, destinations | R9, R10, [control-plane.md](./contracts/control-plane.md#destination-policy) | 2, 4 |
| FR-025 to FR-034 restore | R1, R2, R5, R6, [node.md](./contracts/node.md#restore-sequence) | 5, 8, 9 |
| FR-035 to FR-041 forensics, retention, deletion, immutability | R7, R11, [data-model.md](./data-model.md#forensic-hold) | 5, 10 |
| FR-042 to FR-046 download, roles, CLI | R14, [control-plane.md](./contracts/control-plane.md#default-roles), [cli.md](./contracts/cli.md) | 1, 7 |
| FR-047 to FR-048 Job preemption | R13, [node.md](./contracts/node.md#hold-on-job-disruption) | 11 |
| FR-049 to FR-054 rollout, configuration, observability | R4, R5, R15, [observability.md](./contracts/observability.md) | 1, 4, 13 |

Documentation duties in FR-029 (environment and tokens already in memory) and the shared-state edge case belong to
step 13.

## Testing

| Level | Focus |
|---|---|
| Unit | Strategies and hold rules by table; graph edges in **every event order**; destination checks (rebinding, redirect, mapped and NAT64 addresses); redaction |
| Fuzz | Archive inspector, CRIU decoder, registry error parsing |
| Preflight | One test per setting, each with a forged `spec.dump` and with forged CRIU images; golden archives from containerd and CRI-O |
| Integration | API server, controllers and fake registry: roles per persona, hold against every delete path, namespace deletion, two default stores, gate off/on/off |
| Node e2e | Real capture and restore with containerd and CRI-O; kubelet restart mid-capture; full disk; restore refused with a cached archive |
| Cluster e2e | Cross-namespace Deployment, Job eviction, download |

SC-003, SC-004 and SC-005 are stated as 100%, so their matrices (purpose × persona, namespace × cache state, setting ×
forgery) are exhaustive.

## Risks

| Risk | Mitigation |
|---|---|
| `RestoreContainer` is not adopted in time by runtimes | Legacy fallback on released versions; cold start is impossible either way |
| Archive formats change between runtime versions | Fail closed, golden archives in CI, supported versions documented |
| Imported archives cannot restore into seccomp-confined Pods on the legacy path | Stated limit; lifted by `RestoreContainer` |
| CRIU parses untrusted input with privileges | Preflight, import can be blocked by policy, security review before Beta |
| Uploads do not fit the termination notice | Replacement starts normally (FR-048); warning on short grace periods |
| Same registry identity for images and archives defeats FR-023 | Setup documentation requires separate identities; not detectable by Kubernetes |
| Upstream pod-level checkpoint work may claim the same API group | Coordinate at API review |

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| `restoreFrom` is rejected, not dropped, when the gate is off | FR-049: existing workloads must not cold-start after rollback | Dropping the field makes controllers create Pods that start from the image |
| New CRI RPC | Restore has no supported path on future containerd | A field on `ContainerConfig` is ignored by old runtimes and cold-starts |
| In-tree OCI client | Per-hop destination and credential rules | Libraries would need their transport, auth and redirect handling replaced |
| Three new node-authorizer vertex types | Sharing must be enforced per node and be revocable | Admission-time checks miss revocation and controller-created Pods |
| Published policy ConfigMap | Kubelets cannot know cluster address ranges | Repeating flags on three components drifts and lacks node addresses |
