# Implementation Plan: Container Checkpoint & Restore API

**Branch**: `001-container-checkpoint-restore` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-container-checkpoint-restore/spec.md`

## Summary

Turn the kubelet's node-local checkpoint endpoint into a namespaced API. Users capture a running container, the archive goes to an OCI registry, and other Pods can start from it.

A new built-in API group, `checkpoint.k8s.io/v1alpha1`, holds the objects. A controller accepts requests, assigns them to nodes and manages archive lifetime. The kubelet captures, uploads and restores. The API server streams downloads and enforces holds and permissions in storage. Restore of a single container needs a new CRI call.

Alpha in v1.39 behind `ContainerCheckpointAPI`, off by default.

### Main design choices

| Topic | Choice | Research |
|---|---|---|
| Restore | New CRI RPC `RestoreContainer`. Older runtimes fail instead of cold-starting | R2 |
| Restore limits | The runtime checks process images; the kubelet checks again before start | R3 |
| Cross-namespace consent | Edges in the node authorizer graph, plus a live check before each restore | R8 |
| Holds | Refused inside the storage transaction, for every user, from creation | R10 |
| Permissions by purpose | Storage wrapper with extra verbs, as RBAC does; cannot be disabled | R9 |
| Internal destinations | Checked at connect time; the API server decides for all components | R7 |
| Registry access | Small in-tree client, no new dependency | R5 |
| Unsupported nodes | Node declared features, plus a new check at binding | R14 |
| Job preemption | Capture inside the Pod's existing grace period | R15 |

## Technical Context

**Language/Version**: Go 1.27 (`go.mod`), Protocol Buffers for the CRI and API types

**Primary Dependencies**: In-tree libraries (apimachinery, apiserver, client-go, cri-api, component-helpers). `opencontainers/go-digest` and `image-spec`, already vendored, become direct dependencies through `hack/pin-dependency.sh` and `hack/update-vendor.sh`. No new modules.

**Storage**: etcd for API objects; external OCI registries for archives; node disk under `/var/lib/kubelet/container-checkpoints`

**Testing**: `make test`, `make test-integration`, declarative validation tests, node e2e and e2e with the `ContainerCheckpointAPI` feature label. Fake CRI runtime and an in-process TLS registry for tests

**Target Platform**: Linux nodes; control plane on any supported platform

**Project Type**: Distributed system. Changes to kube-apiserver, kube-controller-manager, kubelet, kubectl and the CRI API; the scheduler needs no code change

**Performance Goals**: Restore from a cached 3 GiB archive in under 30 s at the median (SC-003). Alert to evidence in under 5 min for 4 GiB (SC-002). Store faults reported within 60 s (SC-008). 40 concurrent restores (SC-011)

**Constraints**: Archives up to 64 GiB are streamed, never held in memory. Status messages at most 1 KiB. No behaviour change with the gate off. Archives and registry responses are untrusted input

**Scale/Scope**: 5,000 nodes, each with one filtered watch when the gate is on. Thousands of stores probed every 60 s

No item is left as NEEDS CLARIFICATION. Choices that need an owner's agreement are listed under [Open confirmations](#open-confirmations).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled template and sets no principles. The gates below come from the repository's binding rules in `AGENTS.md`.

| Gate | Before research | After design |
|---|---|---|
| Generated files are never edited by hand; run `make update` | Pass | Pass: types, protobuf, clients, conversions and validations are all generated |
| Dependencies only through `hack/pin-dependency.sh` and `hack/update-vendor.sh`; nothing unwanted | Pass | Pass: no new module; rejected libraries are noted in R5 |
| Staging is the source of truth and never imports `k8s.io/kubernetes` | Pass | Pass: API types, CRI, kubelet config, declared features and kubectl are in staging; everything else in `pkg/` |
| License header on every Go file | Pass | Pass |
| Changes focused and reviewable | At risk: large feature | Pass with the delivery order below |
| Relevant tests, no trivial ones | Pass | Pass: see test focus |
| Actionable, specific errors | Pass | Pass: reasons and message format are contracts |
| Alpha behind a gate, no change when off | Pass | Pass: one deliberate exception, below |

**Exception to "no change when off"**: a kubelet with the gate off still refuses containers that have `restoreFrom`. FR-054 requires it, and no existing workload has the field.

## Project Structure

### Documentation (this feature)

```text
specs/001-container-checkpoint-restore/
├── spec.md
├── plan.md                    # This file
├── research.md                # Decisions R1 to R20
├── data-model.md
├── quickstart.md              # Validation scenarios
├── contracts/
│   ├── api.md                 # Resources, permissions, reasons
│   ├── cri.md                 # RestoreContainer and obligations
│   ├── registry.md            # Artifact, client rules, probe
│   └── cli-and-config.md      # kubectl, flags, metrics, events
├── checklists/requirements.md
└── tasks.md                   # Created by /speckit-tasks
```

### Source Code (repository root)

New directories are marked `+`; the rest are existing files and packages to change.

```text
staging/src/k8s.io/
├── api/checkpoint/v1alpha1/                       + API types
├── api/core/v1/types.go                             Container.restoreFrom
├── api/batch/v1/types.go                            JobSpec.preemptionCheckpoint
├── cri-api/pkg/apis/runtime/v1/api.proto            RestoreContainer, feature flags
├── cri-api/pkg/apis/{services.go,testing/}          Interface and fake
├── cri-client/pkg/                                  Client and fake
├── component-helpers/nodedeclaredfeatures/          ContainerCapture, ContainerRestore
├── kubelet/config/v1beta1/types.go                  containerCheckpoint section
└── kubectl/pkg/cmd/checkpoint/                    + kubectl checkpoint

pkg/
├── apis/checkpoint/{install,v1alpha1,validation}/ + Internal types, defaults, HoldActive
├── apis/core/validation, api/pod, apis/batch/validation
├── checkpoint/
│   ├── registry/                                  + OCI client, message sanitising
│   ├── destination/                               + Address rules, dialer, review client
│   ├── archive/                                   + Bounded metadata reader
│   └── credentials/                               + Store credentials without fallback
├── registry/checkpoint/
│   ├── containercheckpoint/{storage,policybased}/ + Holds, /hold, /release, /archive
│   ├── checkpointstore/, clustercheckpointstore/  +
│   ├── destinationreview/                         +
│   └── rest/                                      + Group registration
├── registry/core/pod/storage/                       Annotation rule on all write paths
├── controller/checkpoint/
│   ├── checkpoint/                                + Accept, queue, assign, import, expire, delete
│   └── store/                                     + Probes
├── controller/job/                                  Preemption capture and replacement
├── kubelet/containercheckpoint/                   + Capture agent, uploader, cache, restore, state
├── kubelet/kuberuntime/                             startContainer, killContainer, computePodActions
├── kubelet/config/, kubelet/metrics/cri/            Static Pod rejection, instrumented CRI
├── controlplane/, kubeapiserver/                    Group, storage version, authorizer wiring
├── features/kube_features.go
└── printers/internalversion/

plugin/pkg/
├── auth/authorizer/node/                            Grant and capture vertices
├── auth/authorizer/rbac/bootstrappolicy/            Roles and controller roles
├── admission/noderestriction/                       Node status writes
└── admission/nodedeclaredfeatures/                  Create-with-node and binding check

cmd/kube-apiserver/, cmd/kube-controller-manager/    Flags, controllers, aggregator priority
hack/lib/init.sh, test/integration/etcd/data.go      New group registration
test/integration/checkpoint/                       + API, authorization and lifecycle
test/e2e/checkpoint/, test/e2e_node/               + e2e; criproxy support for the new RPC
```

**Structure Decision**: Follow the existing layout for a built-in API group, using `lifecycle.k8s.io` as the template. Code shared by the API server, controller manager and kubelet lives in `pkg/checkpoint`, so that destination, credential and message rules have one implementation. The kubelet's new package is named `containercheckpoint` because `checkpointmanager` already means something else there.

## How the parts work together

**Capture**

1. The API server checks purpose permissions and applies defaults. The object starts as `Pending`.
2. The controller reads the Pod live, records its UID, checks the policy, state and store, queues per container, then sets `nodeName`, the limits and the location.
3. The kubelet sees the assignment, checks free disk, reads the Pod live and checks the UID and policy again. Then it calls the runtime.
4. The kubelet checks that the container still runs, hashes the archive, records the digests, uploads and cleans up. For `Migration` it then stops the container.
5. The controller enforces the deadline, cleans up after failures, and expires the object.

**Restore**

1. The scheduler picks a node that declares `ContainerRestore`; binding is checked again.
2. The kubelet pulls the image as usual, then reads the checkpoint live. The authorizer allows this only with consent.
3. It fetches the archive from cache or registry, verifies the digest, and compares image and environment.
4. The runtime prepares the container from the Pod's settings. The kubelet compares the returned settings, then starts it.

Every failure in either flow leaves no archive on the node, and no failed restore leads to a cold start.

## Delivery order

Each step is a separate reviewable series, and the gate stays off throughout.

| Step | Content | Stories |
|---|---|---|
| 1 | Gate, API types, validation, storage, roles, holds, opt-out annotation rules | Base for all |
| 2 | Destination rules, review API, registry client, credentials, stores and probes | 5 |
| 3 | Capture: controller, kubelet agent, node authorization, deletion, download, kubectl | 1, 2, 4 |
| 4 | CRI `RestoreContainer`, `restoreFrom`, consent, declared features, cache | 3 |
| 5 | Import | 7 |
| 6 | Job preemption | 6 |
| 7 | e2e, metrics review, user documentation (FR-058) | All |

Step 3 must not merge without the opt-out checks (Story 2). The CRI change in step 4 needs SIG Node review early, because it has the longest lead time.

## Test focus

Areas where a mistake would be a security or data-loss problem, and which need negative tests:

| Area | Must show |
|---|---|
| Opt-out | Every Pod write path, purpose and requester; the annotation added between assignment and capture; Pod read failing |
| Holds | Delete, delete-collection, finalizer removal, garbage collection, namespace deletion, during capture, through an import of the same digest |
| Consent | Missing and forbidden look the same; withdrawal with a cached archive; mirror Pods; a restoring node writing status |
| Restore limits | Each setting in FR-030; harmless metadata with privileged process images; undetermined settings; older runtime |
| Destinations | Rebinding, redirects, token service, upload location, IPv6 forms, cluster-store exemption not reused by a namespace store |
| Credentials | No fallback to node credentials; none sent to another host; none in messages or logs |
| Untrusted input | Path traversal, gzip bombs, very many entries, control characters, oversized manifests |
| Lifecycle | Kubelet restart in each phase, late upload after failure, shared digests, one-hour release |
| Version skew and gate off | Older kubelet, direct binding, gate off on each component |

## Risks

| Risk | Effect | Response |
|---|---|---|
| No runtime implements `RestoreContainer` | Restore cannot be shown end to end | Fakes in tests; early work with runtime maintainers; Story 1 is useful without it |
| Runtime implements the settings check wrongly | Privilege escalation through a crafted archive | Kubelet's second check, conformance cases in `cri-tools` |
| New cross-namespace path to Secrets in the node authorizer | A mistake exposes store credentials | Separate vertices, dedicated graph tests, SIG Auth review |
| Control plane connects to tenant-chosen hosts | Server-side request forgery, resource use | Connect-time checks, strict limits, separate worker pools |
| Large downloads through the API server | Bandwidth use | Low concurrency limits; can be tuned |

## Open confirmations

Decided here because nobody was available. None blocks `/speckit-tasks`.

1. The ten PRD departures in the spec, by the PRD owners and SIG Auth.
2. `RestoreContainer` and its obligations, by SIG Node and runtime maintainers (R2, R3).
3. For the default store, push is verified by the first upload, not by the probe. This is narrower than FR-018 (R6).
4. Registries behind an egress proxy are not supported in Alpha (R7).
5. An added field, `retentionSeconds`, expresses retention from capture time (R10).
6. A Job replacement that cannot restore stays in `RestoreFailed`; it is not replaced by a cold Pod (R15).
7. The metric and event list, against PRD §10, which is not in this repository (R20).

## Complexity Tracking

| Addition | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New CRI RPC | One container must be restored beside cold ones, and older runtimes must fail | A new field on `CreateContainer` is ignored by older runtimes, which then cold-start |
| `CheckpointDestinationReview` API | Kubelets must refuse cluster-internal addresses but may not list nodes | Publishing the address list is large and discloses it; local CIDR configuration misses Pod addresses |
| In-tree registry client | Every hop needs address, credential and size rules | Libraries add dependencies, one of them unwanted, and must still be constrained |
| Extra verbs and two subresources | Responders and editors both create checkpoints, with different rights | Plain RBAC cannot see the purpose; granting `update` to responders would let them share any checkpoint |
| Two extra vertex types in the node authorizer | Consent must hold before a node can read anything | A check only in the kubelet would trust the node |
