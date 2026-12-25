# Implementation Plan: Just-in-Time Workload Access

**Branch**: `001-jit-workload-access` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-jit-workload-access/spec.md`

## Summary

Add a request/approve API that gives engineers time-bound, recorded `exec`, `attach` and `port-forward` access to workloads and delegated nodes, behind the Alpha gate `WorkloadAccessRequests`.

- A new API group stores requests, recordings, policies and node delegations.
- A new authorizer mode allows covered connections without side effects.
- The pod session handlers in kube-apiserver make the binding decision: they atomically reserve a session on the request object, start a recording, and only then connect. They also enforce revocation and expiry, so neither depends on the controller.
- A controller in kube-controller-manager handles debug pods, final states, escalation, events and retention.
- `kubectl access` is the user interface. Existing `kubectl exec` and friends are unchanged.

## Technical Context

**Language/Version**: Go 1.27 (`go.mod`)

**Primary Dependencies**: In-tree only: `k8s.io/apiserver`, `client-go`, `cri-streaming`, `streaming`, `kubectl`, `pod-security-admission`. No new vendored modules.

**Storage**: etcd through the generic registry. Requests are capped by design well below etcd's object limit. Recordings are 256 KiB immutable chunks, not held in the watch cache.

**Testing**: `make test`, `make test-integration` (two API servers and a fake kubelet), `test/e2e/auth`, `test/cmd`, declarative validation and API round-trip tests

**Target Platform**: Kubernetes control plane on Linux; kubectl on all platforms. Windows workloads are supported; Windows node debugging is not.

**Project Type**: Kubernetes API, control plane and CLI feature

**Performance Goals**: At most 1 s added to first prompt at p99 (SC-007). Expected cost is about four etcd round trips. No added cost outside session requests.

**Constraints**: Sessions close within 30 s of ending; exact session limits across servers; no unrecorded request-backed session; no behaviour change with the gate off

**Scale/Scope**: 256 sessions and 50 requester changes per request; 16 MiB per session and 256 MiB of recordings per namespace by default

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template and sets no gates. The rules in `AGENTS.md` are used instead.

| Gate | Before research | After design |
|---|---|---|
| Generated files come only from `make update` | Pass | Pass: generated output is its own commit |
| No `go.mod` hand edits | Pass | Pass: no new dependencies |
| Staging never imports `k8s.io/kubernetes` | Pass | Pass: staging changes are generic hooks; policy lives in `pkg/` |
| Licence headers; lowercase single-word packages | Pass | Pass: `workloadaccess`, `debugpod`, `recording` |
| Focused, reviewable changes | At risk: large feature | Pass with the delivery sequence below |
| Meaningful tests | Pass | Pass: see Test Strategy |

## Architecture

```text
kubectl exec ─▶ authenticate ─▶ authorize ─▶ admission ─▶ pods/exec handler
                (grant tokens:   (guard, then               │
                 session paths    WorkloadAccess,           ├─ covered: Session manager
                 only)            then RBAC)                │    reserve ▸ header chunk ▸ kubelet ▸ record
                                                            ├─ standing: as today, flagged if JIT
                                                            └─ neither: 403
                                       etcd ◀── requests, recordings
                                         ▲
kube-controller-manager ─────────────────┘ debug pods, final states, events, retention
```

`pkg/workloadaccess` holds the shared logic, so the authorizer, handlers, registry and controller cannot disagree about whether a request covers something:

| Package | Responsibility |
|---|---|
| `scope` | Compare scopes, classify amendments, compute effective phase |
| `identity` | Same-person, ownership, and human checks |
| `coverage` | Does this request cover this pod and verb; workload ownership |
| `debugpod` | Build and validate the exact debug pod shape |
| `grant` | Token claims, signing, path-limited authenticator |
| `session` | Reservation, monitor, stream executors, standing-access decision |
| `recording` | Buffering, chunking, storage budget, format |

The session manager is created once in `pkg/controlplane/instance.go` from the REST options getter, and passed to both the core and `workloadaccess` storage providers. In-process stores are what make approvals, sessions and recordings unwritable over HTTP.

### Rules implementers must not relax

1. Authorization reads `status.approved`, never `spec`, token claims or severity.
2. The handler never treats "no covering request" as proof of standing access; it re-authorizes without `WorkloadAccess` ([R3](./research.md#r3-avoiding-an-authorizeconnect-race)).
3. A failed reservation or recording refuses the connection. There is no fallback to standing access.
4. No client data is copied before the header chunk and the `Active` state are stored.
5. Request-backed sessions never use raw passthrough, even with `ExtendWebSocketsToKubelet`.
6. Debug pod checks apply to all users, including `system:masters`, in the handler.
7. The PodSecurity exemption requires the controller's own service account **and** the exact pod shape ([R18](./research.md#r18-pod-security-exemption)).
8. Token values, recording data and command lines are never logged.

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
│   ├── authorization.md
│   ├── sessions.md
│   └── kubectl-and-configuration.md
└── tasks.md              # created by /speckit-tasks
```

### Source Code (repository root)

New:

```text
staging/src/k8s.io/api/workloadaccess/v1alpha1/        # external types
pkg/apis/workloadaccess/{install,v1alpha1,validation}/ # internal types, defaults, validation
pkg/registry/workloadaccess/
├── workloadaccessrequest/{,storage}/                  # strategy; status, approval, revocation, token
├── workloadaccessrecording/{,storage}/
├── workloadaccesspolicy/{,storage}/
├── workloadaccessnodedelegation/{,storage}/
└── rest/                                              # storage provider
pkg/workloadaccess/{scope,identity,coverage,debugpod,grant,session,recording,metrics}/
plugin/pkg/auth/authorizer/workloadaccess/             # authorizer and grant guard
plugin/pkg/admission/workloadaccess/
pkg/controller/workloadaccess/{,config,metrics}/
cmd/kube-controller-manager/app/workloadaccess.go
staging/src/k8s.io/kubectl/pkg/cmd/access/
test/integration/workloadaccess/
test/e2e/auth/workloadaccess.go
test/cmd/access.sh
```

Changed:

```text
pkg/features/kube_features.go                          # gate, depends on APIServerIdentity
pkg/registry/core/pod/rest/subresources.go             # session decision for exec, attach, portforward, proxy
pkg/registry/core/pod/storage/storage.go, pkg/registry/core/rest/storage_core.go
pkg/controlplane/instance.go                           # session manager, provider, API enablement
pkg/kubeapiserver/authorizer/{config,reload}.go, authorizer/modes/modes.go
pkg/kubeapiserver/authenticator/config.go, options/{authentication,authorization,plugins}.go
pkg/kubeapiserver/default_storage_factory_builder.go   # disable watch cache for recordings
cmd/kube-apiserver/app/options/                        # flags and cross-option validation
cmd/kube-apiserver/app/aggregator.go, hack/lib/init.sh # group registration
cmd/kube-controller-manager/                           # descriptor, names, options, config
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/       # roles and controller role
plugin/pkg/admission/security/podsecurity/admission.go
pkg/printers/internalversion/printers.go
staging/src/k8s.io/apiserver/pkg/authorization/authorizer/      # "state unavailable" error
staging/src/k8s.io/apiserver/pkg/endpoints/filters/authorization.go  # map it to 503
staging/src/k8s.io/apiserver/pkg/util/proxy/streamtranslator.go # optional WrapExecutor
staging/src/k8s.io/kubectl/pkg/cmd/{cmd.go,util/helpers.go}
cluster/gce/gci/configure-helper.sh                    # audit level for the token subresource
test/integration/etcd/data.go
```

**Structure Decision**: Follow the `lifecycle.k8s.io` layout for the API, registry and controller. Shared policy logic goes in `pkg/workloadaccess`, because three binaries' worth of callers must agree on it. Only generic hooks go into staging.

## Delivery Sequence

Each step builds and passes tests. Nothing is reachable until the gate is on.

| # | Change | Delivers |
|---|---|---|
| 1 | API types, validation, registries, gate, generated code | – |
| 2 | `scope`, `identity`, filing, approval, revocation, policy, JIT label admission, roles | FR-001–011, 043, 044, 052 |
| 3 | Staging hooks: executor wrapper, 503 mapping | – |
| 4 | Recording store, session manager, monitor, handlers | US2, US3, US5 |
| 5 | Authorizer mode and startup validation | US1 usable end to end |
| 6 | Controller: final states, crash recovery, retention, events, escalation, hook | US3, US8 |
| 7 | Amendments | US4 |
| 8 | Grant tokens and guard | US6 |
| 9 | Node delegation, debug pods, PodSecurity exemption | US7 |
| 10 | `kubectl access` | FR-045, 041, 046 |
| 11 | E2E, operator and migration guide, audit policy | FR-042, SC checks |

The authorizer comes after recording on purpose: no intermediate commit can grant an unrecorded session. Until step 7, `spec` is immutable once a request is Active. Until step 9, Node targets are rejected.

The operator and migration guide is drafted in this directory as `operator-guide.md`, for kubernetes/website. It covers finding and removing standing access (including that built-in `edit` and `admin` contain it), enable and disable order, revoking before disabling, audit level for tokens, etcd sizing, and the limits below.

## Test Strategy

| Level | Focus |
|---|---|
| Unit | Amendment classification table; identity rules with missing UIDs; effective phase with a fake clock; ownership forgery; debug pod shape; config ordering errors; terminal filter |
| Protocol matrix | exec and attach over SPDY v1–v4 and WebSocket v1–v5, port-forward over SPDY, legacy WebSocket and tunnel: output, exit code, half-close, resize, recording content |
| Integration, two servers | 100 concurrent connections with limit 1; revocation on the other server; revoke between authorize and connect; storage failure mid-session; stale watch; server death; concurrent storage budget; approve racing edit |
| Negative security | Self-approval through every identity variant; service accounts; token on every other endpoint and TokenReview; `system:masters` into debug pods; forged annotation; ownerReference deletion; status and recording writes as cluster admin; `view` reading recordings; RoleBinding-only label change |
| Gate off | Bootstrap role fixtures, PodSecurity behaviour and session handlers unchanged |
| E2E | Quickstart scenarios 1–7 on a real node |

## Decisions to confirm

Made without anyone available to ask. The spec's own [PRD deviations](./spec.md#deviations-from-the-prd) also still need the PRD owners.

| # | Decision | Why it needs a human |
|---|---|---|
| 1 | Gate registered at 1.38 until the tree is bumped, then moved to 1.39; merge waits for the bump | Release timing |
| 2 | No default node debug image | Someone must own, scan and publish one, or accept that operators supply it |
| 3 | 16 MiB per session, 256 MiB per namespace | Depends on real session volume. Large clusters may need a separate etcd for recordings |
| 4 | Removing a target or verb closes sessions using it | The spec says reductions apply immediately, but does not say what happens to open sessions |
| 5 | Nobody, including cluster admins, can delete a request before retention ends | Stricter than FR-038, which names only requesters and namespace admins |
| 6 | At most 256 session entries per request, even when "unlimited" | Not in the spec; follows from storing sessions atomically with the request |

## Known Limits

- **Direct kubelet access**: a principal with cluster-scoped `nodes/proxy` can reach any container through the kubelet API, including debug pods, unrecorded. FR-030 is therefore met for the pod API but not for this path. Closing it needs a kubelet change, outside the PRD's scope. Such a principal already has root-equivalent control of nodes. The guide tells operators to audit this permission.
- **Direct etcd access** bypasses everything, as for all of Kubernetes.
- **Interactive recordings can lose up to 10 s** if an API server crashes; they are marked incomplete.
- **Encryption key rotation** does not rewrite existing recordings.
- **An API server restart** ends its sessions, as today, and each counts towards its limit.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Enforcement in authorizer, handler and admission | Each sees something the others cannot: access checks, live streams, pod writes | An authorizer alone cannot count sessions, record, or bind `system:masters` |
| In-process writes instead of a loopback client | FR-038: evidence writable only by the system | HTTP writes could be made by anyone holding broad permissions |
| Terminating client protocols in the API server | Recording needs decoded streams | Raw passthrough yields unusable framing |
| Three small changes in staging | v5 recording and retryable errors | Copying the stream translator into `pkg/` would drift |
| Separate grant-token authenticator | FR-024 | The shared token chain also serves TokenReview and every endpoint |
