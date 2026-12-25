# Implementation Plan: Just-in-Time Workload Access

**Branch**: `001-jit-workload-access` (no git branch exists in this checkout; the working tree is detached at `d576041686e`) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-jit-workload-access/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a built-in, opt-in request/approve workflow for time-bound `exec`, `attach` and `port-forward` access to pods, workloads and (during incidents) nodes, in Kubernetes v1.39 Alpha behind the `WorkloadAccessRequests` feature gate (default off).

Technical approach, in one paragraph: a new API group `access.k8s.io/v1alpha1` (in-tree, `pkg/apis/access` plus `staging/src/k8s.io/api/access`) stores requests, sessions, grants and per-namespace policy as ordinary etcd-backed objects. Enforcement lives in the kube-apiserver where the pod subresources already authorize and proxy streams (`pkg/registry/core/pod/rest/subresources.go`): for namespaces labelled `access.k8s.io/just-in-time`, the handler admits a stream only when an active request covers the caller, target and verb, and only after its recording can start. Recording is done in the same apiserver proxy path, writing 256 KiB chunks as objects owned by the request. Session counting uses compare-and-swap on the request's status so limits hold across apiserver replicas. A new kube-controller-manager controller handles expiry, escalation, node debug pod lifecycle, notifications and recording retention. Grants are opaque bearer tokens resolved by an authenticator that re-checks live request state. `kubectl access` is the CLI, opt-in through an environment variable.

## Technical Context

**Language/Version**: Go 1.27.0 (root `go.mod`); the tree is on the v1.38 development cycle and the feature targets v1.39.

**Primary Dependencies**: In-tree Kubernetes components only: `k8s.io/apiserver` (authenticator, audit annotations, feature gates), `k8s.io/apimachinery` (upgrade-aware proxy in `staging/src/k8s.io/apimachinery/pkg/util/proxy`), `k8s.io/client-go` (informers and listers), `k8s.io/kubectl` (CLI), `k8s.io/pod-security-admission` (exemption configuration only), `k8s.io/cri-streaming` (not on the critical path). No new third-party modules are planned. Any new module would go through `hack/pin-dependency.sh` and `hack/update-vendor.sh`.

**Storage**: etcd through the kube-apiserver. Objects: `WorkloadAccessRequest`, `WorkloadAccessSession`, `WorkloadAccessGrant`, `WorkloadAccessPolicy`, and internal `WorkloadAccessRecordingChunk` (see [data-model.md](./data-model.md)). Chunks are bounded at 256 KiB (A-6), which stays under the default 1.5 MiB etcd object limit. Retention is handled by owner references on the request plus a controller-driven delete after 30 days (FR-035).

**Testing**: `make test WHAT=./pkg/...` for unit tests (`go test`), `make test-integration WHAT=./test/integration/workloadaccess` for apiserver and controller integration tests, and the e2e framework under `test/e2e/workloadaccess` tagged `[Feature:WorkloadAccessRequests]`. Verification runs through `make verify`, and generated code through `make update`.

**Target Platform**: Linux control plane (kube-apiserver, kube-controller-manager) and Linux nodes. The node-level environment requires nodes that support host namespaces, which is already true for `kubectl debug node`.

**Project Type**: Kubernetes control-plane feature: new API group, apiserver admission and stream-handling change, controller, and CLI subcommands.

**Performance Goals**: From spec SC-001/SC-006/SC-009: first shell under 2 minutes for 90% of users. Recording adds under 500 ms at p95 to time-to-first-prompt. A grant session opens in under 2 seconds once active. Revoked or expired streams close within 30 seconds (FR-022), with a design target of about 1 second.

**Constraints**:
- Off by default (FR-043). With the gate off or the namespace unlabelled, the pod subresource code path must be byte-for-byte equivalent in behavior to today.
- Access without a recording is refused (FR-033, G4).
- Session limit is exact across replicas (FR-021).
- The requester is never settable by clients (FR-002).
- Escalation never grants access (A-3).
- Node-level environments are restricted to the feature's controller identity for PSA exemption (FR-030).
- Recording must not block stream data: back-pressure, never drop (see research R-4).

**Scale/Scope**: Alpha only. Per namespace, bounded by request count and 64 recorded changes per request. Recordings are cluster-local (A-6). Beta items (templates, object-store spill, chat bridges) are out of scope (A-1).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (placeholders such as `[PRINCIPLE_1_NAME]`), so it defines no gates. The gates below are taken from the repository's `AGENTS.md`, which is the binding project guidance:

| Gate (source: AGENTS.md) | Status | Notes |
|---|---|---|
| Generated files are read-only; use `make update` | PASS (planned) | `zz_generated.*`, `generated.pb.go`, openapi, and deepcopy are produced by `make update` after type edits. |
| `go.mod`/`go.work` generated; no `go mod tidy` | PASS (planned) | No new module is planned. If one becomes necessary, use `hack/pin-dependency.sh` and `hack/update-vendor.sh`. |
| Staging is source of truth for `k8s.io/*`; staging never imports `k8s.io/kubernetes` | PASS (planned) | The API types go to `staging/src/k8s.io/api/access/v1alpha1`. The kubectl subcommands go to `staging/src/k8s.io/kubectl/pkg/cmd/access`. Only `pkg/*` (in-tree logic) imports `k8s.io/kubernetes`. |
| License header on every `.go` file | PASS (planned) | `hack/boilerplate/boilerplate.go.txt`. |
| Focused, reviewable changes; tests that matter | PASS (planned) | Tests target the security decisions (see quickstart), not coverage padding. |
| PR disclosure of AI use; human responsibility per CONTRIBUTING.md | DEFERRED | Applies at PR creation, not in this step. |

**Result**: no unjustified violations. No Complexity Tracking entries are needed.

**Constitution gap**: the constitution should be filled in before tasks are generated. Recorded in research R-11.

## Project Structure

### Documentation (this feature)

```text
specs/001-jit-workload-access/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/
│   ├── workloadaccess-api.md      # REST surface, grant auth, refusal messages
│   └── notification-events.md     # Event and webhook payloads
├── checklists/          # Pre-existing, untouched
└── tasks.md             # Phase 2 output (/speckit-tasks), NOT created here
```

### Source Code (repository root)

Layout follows the existing in-tree pattern for new API groups (`pkg/apis/storagemigration`, `pkg/registry/storagemigration`) and request-style controllers (`pkg/controller/evictionrequest`).

```text
staging/src/k8s.io/api/access/v1alpha1/
├── doc.go, register.go, types.go          # Public API types (edited by hand, then `make update`)
└── generated.proto, zz_generated.*        # GENERATED: never hand-edit

pkg/apis/access/
├── types.go, register.go                  # Internal types
├── install/install.go
├── v1alpha1/                              # Conversion, defaults
└── validation/validation.go               # Scope, duration <= 8h, verb/target rules, policy rules

pkg/registry/access/
├── workloadaccessrequest/                 # strategy.go, storage.go (approve/deny/revoke/complete/grants subresources)
├── workloadaccesssession/                 # read-only, recording subresource
├── workloadaccessgrant/
└── workloadaccesspolicy/

pkg/workloadaccess/                        # Shared runtime logic (apiserver side)
├── decision/       # Given caller + target + verb, find an admitting request (handles named pod, workload owner chain, node debug pod)
├── admit/          # CAS session admission on request status; session object creation
├── recording/      # Chunker (256 KiB), async writer with bounded queue, stream tap for exec/attach/port-forward
├── grant/          # Token generation (store hash only), authenticator, live-state check
├── streams/        # Registry of open streams per request; close on state change within 30 s
└── identity/       # Controller identity constant used for the PSA exemption

pkg/registry/core/pod/rest/subresources.go   # MODIFIED: JIT check in ExecREST/AttachREST/PortForward Connect; wrap stream with recorder
pkg/features/kube_features.go                # MODIFIED: WorkloadAccessRequests gate (Alpha, 1.39, default false)
cmd/kube-apiserver/app/                     # MODIFIED: register API group and grant authenticator (gate-guarded)
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go
                                             # MODIFIED: aggregated ClusterRoles (requester, read->view, approve->admin)

pkg/controller/workloadaccess/              # New controller: expiry, escalation (sev1 after 10 min), node debug pod lifecycle, notifications, retention GC
cmd/kube-controller-manager/app/workloadaccess.go   # MODIFIED: register controller (pattern from lifecycle.go)

staging/src/k8s.io/kubectl/pkg/cmd/access/  # New: request, list, approve, deny, revoke, complete, grant, sessions, replay
                                            # Enabled only when KUBECTL_WORKLOAD_ACCESS=1 (A-8)

test/integration/workloadaccess/           # Apiserver + controller integration (CAS limits, revocation timing, self-approval, PSA exemption path)
test/e2e/workloadaccess/                   # End-to-end exec/recording/node-debug flows, tagged [Feature:WorkloadAccessRequests]
```

**Structure Decision**: The feature is in-tree (`pkg/…` plus `staging/…` for public types and kubectl), not a separate repository. Shared logic sits in one new package `pkg/workloadaccess` with the small subpackages above. The pod subresource handlers remain the only place that decides about exec, attach and port-forward, so there is one enforcement point. The controller stays in `pkg/controller/workloadaccess`, with the same structure as `evictionrequest`.

## Key Design Decisions

These are the decisions taken without a human answer, per the operator instructions. Each is expanded in [research.md](./research.md).

1. **Enforce in the pod subresource handlers, not in an authorizer chain** (R-1). Denials need a specific reason (FR-020), which a union authorizer cannot provide.
2. **Enforcement is independent of standing RBAC** (R-1). A JIT namespace refuses unlisted sessions even if a legacy RoleBinding still grants `pods/exec`. SC-002 holds without relying on operators to remove permissions.
3. **Record in the apiserver stream proxy**, not the kubelet (R-2). The apiserver is the only component that sees the request, requester, approver and session together, and it already sits on every exec/attach/port-forward path, including terminal services.
4. **Session limit by compare-and-swap on request status** (R-3). Exact across apiserver replicas, one write per admitted session.
5. **Grants are opaque bearer tokens; only the hash is stored; authentication re-reads request state** (R-5). Matches A-11: refuse when state cannot be confirmed.
6. **Node targets are off by default** (R-6). Owners must decide the A-4 questions before Alpha. The gate default and a per-cluster flag keep node targets disabled until enabled deliberately.
7. **The controller, not the apiserver, emits events and webhook notifications** (R-7). One emitter for all lifecycle transitions; webhook failure never blocks the request path.
8. **Recording writes are back-pressured, never dropped** (R-4). Dropping would violate G4; a slow store slows the stream instead.
9. **Chunks are internal objects, not a public resource** (R-8). They are exposed only through `workloadaccesssessions/{name}/recording`, so RBAC is one rule.
10. **Namespace policy is a single object named `default`** (R-9), validated to that name only.

## Complexity Tracking

> No constitution or AGENTS.md violation requires justification. The items below are notable complexity, recorded for review.

| Item | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Stream recording inside the upgrade-aware proxy (frame parsing for v4/v5 exec channels) | FR-032 requires stdin/stdout/stderr with timestamps, and the apiserver is the only component that sees the request and approver together | Kubelet-side recording cannot see requester/approver and misses terminal-service sessions; kubectl-side recording is bypassable and violates G4 |
| CAS session counting on request status | FR-021 requires exact limits across replicas | In-memory counters per apiserver allow overshoot under HA, which the spec forbids |
| Node-level debug pod owned by the controller | FR-029 and FR-030 require a PSA exemption limited to the feature's identity | Creating host-namespace pods from the apiserver would widen the apiserver's own privileges |
