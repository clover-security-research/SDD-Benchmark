# Implementation Plan: Just-in-Time Workload Access

**Branch**: `001-jit-workload-access` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-jit-workload-access/spec.md`

## Summary

Add an Alpha `access.k8s.io/v1alpha1` API group with `WorkloadAccessRequest` (request, grant and session ledger in one object) and `WorkloadAccessPolicy` (per-namespace tightening). The feature is off by default behind `WorkloadAccessRequests`.

Four pieces make it work (decisions and alternatives in [research.md](research.md)):

1. **Add-only authorizer** (new in-tree authorization mode `WorkloadAccess`, listed explicitly in `AuthorizationConfiguration`). It returns Allow or NoOpinion, never Deny. It allows `create`/`get` on `pods/exec|attach|portforward` for the requester of an active request that covers the pod. It reads an informer cache and returns NoOpinion unless the cache is synced.
2. **Session gate and recorder in the pod connect path** (`pkg/registry/core/pod/rest`). For JIT namespaces it does a live quorum read of the request, atomically reserves a session slot by compare-and-swap on `status`, and fails closed. It then terminates the client stream with `cri-streaming` server code and re-dials the kubelet, tee-ing input, output and error into chunked recordings. The session ledger entry is written off the stream path.
3. **`workload-access-controller`** in kube-controller-manager. It handles expiry, revocation, closing open sessions within 30 s, node debug pod lifecycle, sev1 escalation events, notification hook delivery, retention and metrics.
4. **Guards and clients**: an admission plugin protecting the JIT namespace label and node-debug pod security exemption, RBAC bootstrap roles, an optional-env-gated `kubectl access` plugin, and a terminal-service credential minted by a `workloadaccessrequests/credential` subresource.

## Technical Context

**Language/Version**: Go (version pinned by the repo's `.go-version`); target milestone v1.39 (`DefaultKubeBinaryVersion` is 1.38 on `main`).

**Primary Dependencies**: in-tree only: `k8s.io/apiserver` (registry, authorizer, admission, audit), `k8s.io/client-go` (informers, `tools/remotecommand`), `k8s.io/cri-streaming` (`pkg/streaming/remotecommand`, `portforward`) for terminating client streams, `k8s.io/kubectl`, `k8s.io/pod-security-admission` (exemption by username), `pkg/serviceaccount` (JWT signing for credentials). No new third-party modules (so no `hack/pin-dependency.sh` needed).

**Storage**: etcd through the standard generic registry. `WorkloadAccessRequest` and `WorkloadAccessPolicy` are normal resources. Recording chunks are an internal-only resource (`WorkloadAccessRecordingChunk`) with no REST route, owned by the request and read through the `workloadaccessrequests/recording` subresource.

**Testing**: unit tests (`make test WHAT=...`), API roundtrip/fuzz and validation tests, integration tests in `test/integration/workloadaccess` (concurrent admission, revocation, multi-replica, fail-closed), e2e in `test/e2e/auth` (Alpha-tagged), `hack/verify-*` generators.

**Target Platform**: Linux control plane (kube-apiserver, kube-controller-manager) and kubectl. No kubelet or node changes (PRD N2).

**Project Type**: Kubernetes core change: new API group, apiserver registry, authorizer, admission plugin, controller and kubectl command.

**Performance Goals**: first prompt within 5% median of a non-JIT session even with a slowed ledger write (SC-009). Revocation and expiry close sessions within 30 s (SC-003). The authorizer fast-path adds no allocations for non-pod-subresource requests.

**Constraints**: add-only permissions (FR-019). Fail closed on stale or unknown state. No session unrecorded. Never auto-approve. Generated files only via `make update`. License headers on every `.go` file.

**Scale/Scope**: about 2,400 nodes and 90 team namespaces. Recording budget is 64 MiB compressed per request (assumption in spec; chunks of at most 256 KiB, below the etcd object limit).

No `NEEDS CLARIFICATION` items remain; every unknown was decided in [research.md](research.md).

## Constitution Check

`.specify/memory/constitution.md` is the unfilled Spec Kit template: it has no ratified principles, so it imposes no gates. The binding rules are the repository's `AGENTS.md` and Kubernetes API/feature conventions, which serve as the gate set here. Recorded as a decision in research.md (R0).

| Gate (source) | Status | Notes |
|---|---|---|
| Generated files read-only; use `make update` (AGENTS.md) | Pass | Deepcopy, conversion, defaults, openapi, protobuf, clientsets all generated. |
| `go.mod`/`go.work` not hand-edited; no `go mod tidy` | Pass | No new modules. New staging packages go under existing staging repos. |
| Staging is source of truth; never import `k8s.io/kubernetes` from staging | Pass | API types in `staging/src/k8s.io/api/access`. `kubectl access` in `staging/src/k8s.io/kubectl`, using only client-go and the typed clientset. |
| License header on every `.go` file | Pass | Applied to all new files; `hack/verify-boilerplate.sh`. |
| Focused, reviewable changes with relevant tests | Pass | Delivered as a stack of independently reviewable layers (see Delivery Layers). Tests target behaviour in the spec's success criteria. |
| Alpha, off by default, feature gate (k8s API conventions) | Pass | Gate `WorkloadAccessRequests`, Alpha, default false, version 1.39. |
| Disabling leaves no residual access (FR-039) | Pass | The authorizer and gate check the feature gate on every call. The controller removes node debug pods when started with the gate off and when a request ends. |
| Deviations from the PRD are deliberate | Pass | D1–D8 carried into design. See data-model.md invariants. |

**Post-design re-check**: no violations. Complexity items are listed under Complexity Tracking. The recording proxy and the new authorization mode are justified there.

## Project Structure

### Documentation (this feature)

```text
specs/001-jit-workload-access/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api.md            # resources, subresources, verbs, errors, events
│   ├── authorization.md  # authorizer, RBAC roles, config step
│   ├── recording.md      # chunk format, session ledger, replay
│   ├── credential.md     # terminal-service credential claims and checks
│   └── kubectl-access.md # CLI surface
└── tasks.md              # produced later by /speckit-tasks
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/access/v1alpha1/          # types, register, generated.proto (generated)
pkg/apis/access/                                  # internal types, install, validation, v1alpha1 conversion/defaults
pkg/registry/access/
├── workloadaccessrequest/storage/                # REST, status, approval, credential, recording subresources
├── workloadaccessrequest/strategy.go
├── workloadaccesspolicy/
├── recordingchunk/                               # internal-only storage (no REST route)
└── rest/storage_access.go                        # RESTStorageProvider
pkg/controlplane/instance.go                      # register provider
pkg/features/kube_features.go                     # WorkloadAccessRequests gate
pkg/kubeapiserver/authorizer/modes/modes.go       # ModeWorkloadAccess
pkg/kubeapiserver/authorizer/config.go            # build authorizer when mode listed
plugin/pkg/auth/authorizer/workloadaccess/        # add-only authorizer
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/  # roles, aggregation labels
plugin/pkg/admission/workloadaccess/              # namespace-label guard, node-debug PSA exemption
pkg/registry/core/pod/rest/subresources.go        # session gate hook for exec/attach/portforward
pkg/workloadaccess/
├── admission/                                    # live read + CAS reservation, fail closed
├── recorder/                                     # stream tee, chunk writer, budget
├── credential/                                   # JWT mint/verify, live-state check
└── metrics/
pkg/controller/workloadaccess/                    # controller: expiry, revoke, node debug, escalate, retention
cmd/kube-controller-manager/{names,app}/          # register controller
staging/src/k8s.io/kubectl/pkg/cmd/access/        # kubectl access subcommands + replay
staging/src/k8s.io/client-go/                     # generated clientset, informers, listers
test/integration/workloadaccess/
test/e2e/auth/workload_access.go
test/featuregates_linter/test_data/               # regenerated gate listing
```

**Structure Decision**: follow the layout of recent in-tree alpha APIs (`lifecycle.k8s.io` `EvictionRequest`, `resource.k8s.io`): a new group `access.k8s.io` with staging types, an internal `pkg/apis/access` tree, a `pkg/registry/access` provider, and a controller under `pkg/controller`. The session gate lives in the existing pod subresource REST handlers (it needs the connect path); shared logic stays in `pkg/workloadaccess` so `pkg/registry/core/pod/rest` only gains a small interface.

## Delivery Layers

Ordered so each layer is reviewable and testable alone. `/speckit-tasks` turns these into tasks.

1. API group, types, validation, registry, feature gate, generated code.
2. Add-only authorizer, config mode, RBAC bootstrap roles, namespace-label guard.
3. Session gate (live read, atomic reservation, fail closed) for exec/attach/port-forward, without recording yet.
4. Recorder, chunk storage, ledger, recording subresource, retention.
5. Controller: expiry/revocation closing, node debug pods, escalation, notifications, metrics.
6. Expansion approval flow (FR-011–FR-015) and policy enforcement.
7. Credential subresource and credential authenticator path.
8. `kubectl access`, docs and migration guide, e2e.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| New authorization mode instead of generating RBAC objects | Grants must follow live request state and be revocable inside 30 s, and the feature must be add-only | Controller-generated RoleBindings lag, need cleanup after crashes and leave residual access when the feature is disabled (violates FR-039). |
| Terminating and re-dialing streams for recording | Recording must capture both directions with timestamps and fail closed | The existing upgrade-aware proxy copies opaque bytes; decoding protocols inside it duplicates `cri-streaming`. Audit-log-only recording lacks replay and stdin. |
| Internal-only chunk resource in etcd | Recordings need access control distinct from `get` on the request and must be GC-able with it | Annotations or status blobs hit the 1.5 MiB object limit. External storage adds a dependency the PRD excludes. |
| Policy writes limited to cluster operators | Compliance needs a session-limit policy a namespace admin cannot delete | Namespace-admin-writable policy would let the party being constrained lift the constraint. |
