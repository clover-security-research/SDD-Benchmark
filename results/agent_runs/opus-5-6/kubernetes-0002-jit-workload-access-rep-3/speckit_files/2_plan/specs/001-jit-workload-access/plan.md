# Implementation Plan: Just-in-Time Workload Access

**Branch**: `001-jit-workload-access` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/001-jit-workload-access/spec.md`

## Summary

Engineers file a `WorkloadAccessRequest`; a different person approves it; ordinary `kubectl exec`, `attach` and `port-forward` then work until it ends, with every session recorded.

The approach is a new API group, `access.k8s.io/v1alpha1`, and one enforcement point: a **session gate** inside the three pod connect handlers in kube-apiserver. For each attempt the gate reads live state, counts the session atomically, stores its record, and only then opens the stream through a recorder. Approval and amendment logic runs in the API registry, in the same write as the change. A controller handles only what can safely be late: clean-up, node debug pods, escalation and notifications. If it stops, access still expires and nothing is granted.

## Technical Context

**Language/Version**: Go, at the version pinned in `.go-version` and `go.mod`

**Primary Dependencies**: Existing in-tree modules only: `k8s.io/apiserver`, `client-go`, `streaming`, `cri-streaming`, `kubectl`, `component-base`. No new third-party modules

**Storage**: etcd through the generic registry. Recording chunks are API objects, eligible for `EncryptionConfiguration`

**Testing**: Go unit tests, `test/declarative_validation`, `test/integration` with real etcd and multiple API servers, `test/cmd` for kubectl, `test/e2e` for real kubelets

**Target Platform**: Linux control plane. Pod sessions work on any node OS; node debugging is Linux only in Alpha

**Project Type**: Additions to kube-apiserver, kube-controller-manager and kubectl. No kubelet changes

**Performance Goals**: Under 1 second added at p99 to open a session (SC-008), from about six etcd round trips. Sessions close within 30 seconds (SC-005)

**Constraints**: Fail closed. No behaviour change with the gate off or in namespaces not opted in. At most 4 MiB buffered per session and 256 MiB per API server

**Scale/Scope**: Alpha: hundreds of requests per namespace, 100 concurrent sessions per API server, 2 GiB of recordings. 5 kinds, 1 controller, 1 admission plugin, 2 authorizers, 1 authenticator, 1 kubectl command group

No open clarifications remain; decisions are in [research.md](./research.md).

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template, so it defines no gates. The constraints in `AGENTS.md` are used instead.

| Gate | Before research | After design |
|---|---|---|
| Generated files only through `make update` | Pass | Pass |
| No hand edits to `go.mod` or `go.work` | Pass | Pass: `cri-streaming` is already a root dependency |
| Staging never imports `k8s.io/kubernetes` | Pass | Pass: staging changes are generic hooks, API types and kubectl |
| Licence header on every Go file | Pass | Pass |
| Focused and reviewable | At risk: large feature | Pass with the split under [Delivery](#delivery) |
| Meaningful tests only | Pass | Pass: tests target security properties, listed in [quickstart.md](./quickstart.md) |
| Specific, actionable errors | Pass | Pass: error tables in the contracts |
| AI use disclosed, human author responsible (`CONTRIBUTING.md`) | Applies to PRs | Applies to PRs |

## Design

### Session flow

```text
client -> authenticate -> impersonate -> fence authorizer -> configured authorizers -> grant authorizer
       -> CONNECT admission -> Connect()
          gate: live Namespace -> matching request -> create Session -> count (CAS)
       -> decode stream -> recorder -> kubelet (pod UID pinned)
```

The grant authorizer lets a requester reach the gate; it never replaces it. Full order and responses: [contracts/session-gate.md](./contracts/session-gate.md).

### Main components

| Component | Responsibility | Requirements |
|---|---|---|
| Request registry | Identity, validation, narrowing or widening, approval, revocation, policy, deletion | FR-001 to FR-018, FR-029, FR-035, FR-038, FR-041 |
| Session gate | Matching, exemption, counting, audit | FR-019 to FR-023, FR-045 |
| Recorder | Decode, buffer, store, enforce limits, close | FR-031 to FR-033 |
| Session monitor (per API server) | Close sessions when access ends | FR-030 |
| Grant token authenticator, fence | Tokens usable only for their own request's sessions | FR-024 to FR-028 |
| `WorkloadAccess` admission plugin | Protect JIT mode and controller references | FR-004, FR-047 |
| Controller | Stored expiry, escalation, node pods, events, notifications, retention, orphans | FR-013, FR-036, FR-037, FR-040, FR-042 to FR-044 |
| `kubectl access` | User commands, safe display and replay | FR-034, FR-048 |

FR-039 is met by built-in roles plus the recording endpoint's node check, FR-046 by the metrics contract, and FR-049 by the migration guide.

### Changes to shared code

These affect code outside the feature and need review by its owners:

| Change | Why | Effect with gate off |
|---|---|---|
| Authorization filters render `APIStatus` errors with their own code | Retryable 503 instead of 500 (FR-020) | None: no in-tree authorizer returns one. An out-of-tree one that did would see its own code |
| Impersonation filters keep the original user in context | Self-approval through impersonation | Value stored, not read |
| New stream-server entry points in `apiserver/pkg/util/proxy` | Record WebSocket v5 and tunnelled port-forward | Unused |
| Audit evaluator wrapper | Keep tokens and recordings out of logs | Not installed |
| Chunks excluded from watch cache, garbage collector and admission webhooks | Memory, and content disclosure | Resource absent |
| `recording` added to long-running subresources | Slow replays | Resource absent |
| `kubectl exec` tolerates a Forbidden pod GET | Node environments and tokens | Server gives the refusal instead of the client |

## Project Structure

### Documentation (this feature)

```text
specs/001-jit-workload-access/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api.md
│   ├── session-gate.md
│   ├── kubectl.md
│   └── operations.md
└── tasks.md              # Created by /speckit-tasks
```

### Source Code (repository root)

```text
staging/src/k8s.io/
├── api/access/v1alpha1/                         # New: types
├── apiserver/pkg/endpoints/filters/             # Changed: authorization.go, impersonation/
├── apiserver/pkg/endpoints/request/             # Changed: original user in context
├── apiserver/pkg/util/proxy/                    # New files: v5 stream server, tunnelling server
├── client-go/                                   # Generated clients, informers, listers
└── kubectl/pkg/cmd/
    ├── access/                                  # New: command group and replay filter
    ├── exec/exec.go                             # Changed
    └── cmd.go                                   # Changed: registration

pkg/
├── features/kube_features.go                    # Changed: WorkloadAccessRequest
├── apis/access/{install,v1alpha1,validation}/   # New: internal types, defaults, validation
├── registry/access/
│   ├── workloadaccessrequest/                   # New: strategy, scope comparison, approval, revocation, token
│   ├── workloadaccesssession/                   # New: including recording endpoint
│   ├── workloadaccessrecordingchunk/            # New
│   ├── workloadaccesspolicy/                    # New
│   ├── nodeaccessdelegation/                    # New
│   └── rest/                                    # New: storage provider
├── workloadaccess/                              # New: shared by API server components
│   ├── evaluate/                                # Pure matching, expiry and ownership rules
│   ├── identity/                                # Human checks, same-person check, cluster-wide check
│   ├── gate/                                    # SessionGate, counting, monitor
│   ├── recording/                               # Frames, buffer, chunk writer, usage
│   ├── authorizer/                              # Fence and grant
│   ├── token/                                   # Issue and authenticate
│   └── audit/                                   # Level cap
├── registry/core/pod/rest/subresources.go       # Changed: call the gate
├── registry/core/rest/                          # Changed: pass the gate through
├── kubeapiserver/{authorizer,authenticator}/    # Changed: wiring
├── kubeapiserver/options/plugins.go             # Changed: plugin order and default
├── kubeapiserver/admission/exclusion/           # Changed: chunks
├── kubeapiserver/default_storage_factory_builder.go  # Changed: watch cache
├── controlplane/                                # Changed: providers, flags, group enablement
└── controller/
    ├── workloadaccess/                          # New: controller and config/
    └── garbagecollector/graph_builder.go        # Changed: ignore chunks

plugin/pkg/
├── admission/workloadaccess/                    # New
└── auth/authorizer/rbac/bootstrappolicy/        # Changed: roles, golden files

cmd/kube-apiserver/app/aggregator.go             # Changed: group priority
cmd/kube-controller-manager/                     # Changed: descriptor, options, names
hack/lib/init.sh                                 # Changed: group version list
docs/workload-access-migration.md                # New

test/
├── declarative_validation/access/               # New
├── integration/workloadaccess/                  # New
├── integration/etcd/data.go                     # Changed
├── cmd/access.sh                                # New
└── e2e/auth/workloadaccess.go                   # New
```

**Structure Decision**: Follow the `lifecycle.k8s.io` layout for API, registry and controller. Put logic shared by the authorizer, authenticator, gate and registry in `pkg/workloadaccess`, so there is one definition of "does this request cover this session". `evaluate` takes data and a clock and does no I/O, which makes the security rules testable as tables.

## Delivery

Each row is one or more reviewable PRs. The gate stays off throughout, and JIT mode cannot be enabled until row 4 is complete, so no merged state offers partial protection.

| # | Content | Stories |
|---|---|---|
| 1 | Gate, types, validation, generated code, empty registries | - |
| 2 | Shared-code hooks, each with its owners | - |
| 3 | Request registry: filing, approval, revocation, amendments, policy; roles | 1, 4, 5 |
| 4 | Gate, counting, recorder, monitor, grant authorizer, admission plugin | 1, 2, 3, 5, 10 |
| 5 | Controller: expiry, events, escalation, notifications, retention | 2, 8 |
| 6 | `kubectl access`, replay, recording endpoint | 1, 7 |
| 7 | Grant tokens | 6 |
| 8 | Node delegation and debugging environments | 9 |
| 9 | Fault, race and scale tests; migration guide | All |

Recording ships with enforcement, not after it: a gate that admits unrecorded sessions would break FR-031. If time runs short before code freeze (2027-02-12), rows 7 and 8 can move out of Alpha without weakening the rest; the API must then reject Node targets.

## Risks

| Risk | Response |
|---|---|
| Eleven spec decisions await product-owner approval | Reversing widening, node approval or token scope would change the registry, gate and token design. Confirm before row 3 |
| A Kubernetes enhancement proposal and API review are needed, about seven weeks before freeze | Start both with row 1. This is the main schedule risk |
| Master is still 1.38 | The gate cannot be enabled until the 1.39 bump ([R1](./research.md#r1-api-placement)) |
| Terminating streams may differ subtly from pass-through (exit codes, resize, half-close) | Run the existing exec and port-forward suites through the gate as well as the protocol matrix |
| Default namespace limit (128 MiB for 30 days) may fill and block access | Warning event and metrics at 80%; validate defaults with design partners |
| Recordings add load to etcd | Limits, no watch cache, paged clean-up; scale test in row 9 |
| Recorded input can include typed passwords | Separate reader permission, encryption at rest, stated in the migration guide |
| Creating pods or adding debug containers gives similar access | Out of scope; covered in the migration guide (FR-049) |

## Complexity Tracking

No gate violations. These choices add complexity beyond the simplest design:

| Choice | Why needed | Simpler alternative rejected because |
|---|---|---|
| Two authorizers and a gate | Allowing, restricting tokens, and counting happen at different points | One authorizer cannot count or record, and runs for access reviews too |
| Cluster-scoped chunks with controller clean-up | Out of reach of every namespace role | Namespaced chunks could be read or written through a wildcard Role |
| Terminating streams in kube-apiserver | Content must be decoded for all protocols | Existing handlers pass through opaque bytes |
| Admission plugin beside registry checks | Guards Namespaces, Pods and ReplicaSets, which this group does not own | Registry checks cover only the new kinds |
