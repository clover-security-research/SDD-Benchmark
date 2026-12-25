# Implementation Plan: Just-in-Time Workload Access

**Branch**: `001-jit-workload-access` (spec directory name; the checkout is detached HEAD, so no git branch exists) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-jit-workload-access/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a feature-gated (`WorkloadAccessRequests`, Alpha in v1.39, off by default) namespaced API, `workloadaccess.k8s.io/v1alpha1` `WorkloadAccessRequest`, that is both a request and, once approved, a time-bound grant of `exec`, `attach` and `port-forward` on covered pods (or on a node debug pod). The apiserver enforces the grant through an additional authorizer that only ever adds those three verbs on covered pods, and re-checks the request's current state on every session. Session streams are recorded at the apiserver's pod subresource proxy and replayable with original timing. A new in-tree controller in kube-controller-manager handles lapse, expiry, escalation, retention and notification fan-out. Approval reuses the RBAC `approve` verb pattern that CSR signers use, scoped to the request's namespace. Node targets create a node debug pod in a dedicated, PSA-exempt system namespace so the requester's namespace never has to weaken Pod Security.

The technical approach follows the in-tree `lifecycle` group's `EvictionRequest` alpha (`pkg/apis/lifecycle`, `pkg/registry/lifecycle`), the closest existing request-style alpha API. The decisions behind each element are in [research.md](./research.md).

## Technical Context

**Language/Version**: Go (module `k8s.io/kubernetes`, `go 1.27.0` per `go.mod`)

**Primary Dependencies**: In-tree only. `k8s.io/apiserver` (authorizer chain, audit annotations, streaming and upgrade handlers), `k8s.io/component-base` (feature gates, metrics), `k8s.io/client-go` informers, existing `k8s.io/kubectl` command framework. No new third-party modules.

**Storage**: etcd through the standard generic registry for `WorkloadAccessRequest`, `WorkloadAccessPolicy` and request events. Recording chunks use a dedicated resource prefix (see research R-06). Retention is enforced by the controller.

**Testing**: `go test` unit tests (`make test WHAT=./pkg/registry/workloadaccess/...`), integration tests under `test/integration/workloadaccess` (`make test-integration`), e2e tests under `test/e2e/auth` (`make test-e2e`-compatible, gated by the feature gate), and generated-code verification via `make verify`.

**Target Platform**: Linux control plane (kube-apiserver, kube-controller-manager) and Linux nodes.

**Project Type**: Kubernetes in-tree feature. Spans API types, apiserver registry, authorization, subresource streaming, a controller, kubectl, and tests.

**Performance Goals**: Session admission adds at most one live read of the request object (only on the `Connect` path, not on every authorization check). Revocation closes open sessions within 30 seconds (SC-004); the target is under 5 seconds in the integration environment. Approval requests complete within the normal apiserver write latency.

**Constraints**:
- Fail closed: any uncertainty about request state (cache lag, decode failure, unavailable recording store) refuses the session (A3, FR-029).
- Recording must be established before the session starts (FR-029).
- No change to any decision in a namespace without the JIT label, and no change when the gate is off (FR-040, SC-007).
- Node debug pods must be admitted under the restricted Pod Security level in the requester's namespace, and must not weaken Pod Security for ordinary workloads (A17).

**Scale/Scope**: Alpha. Per-cluster request volume is expected to be in the tens to hundreds of active requests. Recording size per session is capped (default 64 MiB; research R-06). Retention default is 30 days (FR-031).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholders such as `[PRINCIPLE_1_NAME]` are present), so it defines no gates. The gates below come from the repository's `AGENTS.md`, which is the project's real rule set.

| AGENTS.md rule | How this plan complies |
|---|---|
| Generated files are read-only (`zz_generated.*`, `generated.pb.go`); use `make update` | All generated code (deepcopy, conversion, defaults, openapi, protobuf, clientset, applyconfigurations, swagger) comes from `make update`. No hand edits. |
| `go.mod`/`go.work` are generated; use `hack/pin-dependency.sh` and `hack/update-vendor.sh`; never `go mod tidy` | No new third-party modules are planned. If a dependency change becomes necessary it goes through the scripts. |
| Staging is the source of truth for `k8s.io/*`; never import `k8s.io/kubernetes` from staging | The public API types live in `staging/src/k8s.io/api/workloadaccess/v1alpha1`. The kubectl client changes live in `staging/src/k8s.io/kubectl`. Neither imports `k8s.io/kubernetes`. Internal logic lives in `pkg/`. |
| License header on every `.go` file (`hack/boilerplate/boilerplate.go.txt`) | Applied to all new Go files. |
| Keep changes focused and reviewable; add relevant tests, not coverage padding | Changes are split into reviewable slices (see Project Structure and quickstart). Tests target behaviour the spec requires. |
| Comments explain "why", not "what" | Applied to new code. |
| Error messages actionable and specific | Refusals name the rule they break (FR-036) or the missing approval, and include the request name. |
| AI disclosure and `CONTRIBUTING.md` reminder on PR | Recorded in the PR description when the PR is created (out of scope for this step). |

**Result: PASS.** No unjustified violations. The Complexity Tracking table below records the justified additions.

## Project Structure

### Documentation (this feature)

```text
specs/001-jit-workload-access/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output: decisions R-01 to R-12
├── data-model.md        # Phase 1 output: entities, states, validation
├── quickstart.md        # Phase 1 output: runnable validation guide
├── contracts/           # Phase 1 output
│   ├── api.md           # WorkloadAccessRequest API, subresources, credential, errors
│   ├── notifications.md # Structured event payloads for the notification endpoint
│   └── kubectl.md       # Client commands behind the opt-in environment setting
├── checklists/          # Created earlier by Spec Kit (requirements checklist)
└── tasks.md             # Phase 2 output (/speckit-tasks). NOT created by /speckit-plan.
```

### Source Code (repository root)

The layout follows the `lifecycle` (`EvictionRequest`) group and the `storagemigration` alpha group.

```text
staging/src/k8s.io/api/workloadaccess/v1alpha1/
├── types.go                       # Public API types (generated deepcopy/protobuf/swagger from here)
└── register.go, doc.go, ...       # Group registration, generated artifacts via make update

pkg/apis/workloadaccess/
├── types.go, register.go, doc.go  # Internal types
├── install/install.go
├── v1alpha1/                      # Conversion, defaults
└── validation/validation.go       # Spec validation, namespace-policy-independent rules
                                   # (verbs, duration ceiling, node-target verbs, target shape)

pkg/registry/workloadaccess/
├── rest/storage_workloadaccess.go # Group storage provider (gated by WorkloadAccessRequests)
├── request/                       # WorkloadAccessRequest REST storage
│   ├── storage.go                 # main resource, status, approval, credentials, sessions subresources
│   ├── strategy.go                # Field strategy: identity from authenticated user, no client-set requester
│   ├── approval.go                # Approval rules: self-approval, namespace approve, node-target rule, CAS
│   ├── diff.go                    # Field-level diff for update events (FR-015)
│   └── *_test.go
├── policy/                        # WorkloadAccessPolicy (namespace policy, FR-035/036)
└── recording/                     # Recording and session storage (chunked, retention)

pkg/auth/workloadaccess/           # Shared logic used by apiserver and controller (no HTTP code)
├── grant.go                       # Effective grant: min(approved, requested), expiry, 8h ceiling
├── authorizer.go                  # JIT authorizer: adds exec/attach/portforward on covered pods only
├── target.go                      # Pod-to-target matching (pod name, workload owner chain, node debug pod)
└── *_test.go

pkg/kubeapiserver/authorizer/      # Wire JIT authorizer into the authorizer chain (gated)
pkg/registry/core/pod/rest/subresources.go
                                   # Session gate: live state read, recording establishment, session limit CAS,
                                   # stream tee for recording, stream registry for revocation closure
pkg/registry/core/pod/rest/       # (new) session_recording.go, session_registry.go (+ tests)

pkg/controller/workloadaccess/     # kube-controller-manager controller
├── controller.go                  # Lapse (FR-010), expiry state (FR-022), escalation (FR-045), done/revoke sweep
├── nodedebug.go                   # Creates and removes node debug pods (FR-025/026)
├── retention.go                   # Recording retention (FR-031)
├── notify.go                      # Webhook sender with bounded retry (FR-044)
└── *_test.go

pkg/features/kube_features.go      # WorkloadAccessRequests gate, Alpha 1.39, default false
cmd/kube-controller-manager/app/   # Register controller; --workload-access-notification-config flag
cmd/kube-apiserver/app/            # Authorizer wiring; no new flags beyond the gate

staging/src/k8s.io/kubectl/pkg/cmd/access/
├── access.go                      # Command tree, gated by KUBECTL_EXPERIMENTAL_WORKLOAD_ACCESS=1 (A11)
├── request.go, approve.go, revoke.go, list.go, sessions.go, replay.go
└── *_test.go

staging/src/k8s.io/apiserver/pkg/audit/
                                   # Uses existing AddAuditAnnotations; no new audit mechanism

test/integration/workloadaccess/   # apiserver + controller-manager integration (lifecycle, approval, revocation)
test/e2e/auth/workloadaccess_*.go  # End-to-end: file, approve, exec, revoke, replay, node debug (feature-gated)
```

**Structure Decision**: One in-tree feature across the `lifecycle`-style group layout. Public types in staging. Business logic that both the apiserver and the controller need (grant math, target matching, authorizer rules) lives in `pkg/auth/workloadaccess` so it is tested once and cannot diverge between the two components. Session handling extends the existing pod subresource code in `pkg/registry/core/pod/rest` instead of adding a parallel proxy, so the existing exec, attach and port-forward behaviour is untouched when the gate is off.

## Delivery order

Each slice is independently reviewable and keeps `make verify` green. Slices can be separate PRs stacked in this order.

1. **API types, validation, feature gate** (staging types, `pkg/apis/workloadaccess`, gate, generated code). No behaviour yet.
2. **Request storage and approval** (`pkg/registry/workloadaccess/request`, approval rules, self-approval rejection, conflict semantics, events, audit annotations).
3. **Authorizer and session gate** (`pkg/auth/workloadaccess`, authorizer wiring, live state check, session limit CAS, fail-closed behaviour).
4. **Recording and replay** (stream tee for exec, attach, port-forward; recording storage; replay listing).
5. **Revocation and lifecycle controller** (stream registry closure within 30 seconds, lapse, expiry, escalation, retention).
6. **Node targets** (node-pod index check, cluster-operator path, node debug pod, PSA-exempt namespace).
7. **Credentials** (`credentials` subresource, binding to request UID, ceiling at 8 hours).
8. **Namespace policy and notifications** (`WorkloadAccessPolicy`, webhook sender, metrics).
9. **kubectl client** (opt-in command tree) and the migration guide.

## Complexity Tracking

> Constitution Check has no unjustified violations. These items are added complexity, justified against the spec.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| New built-in API group in-tree (`workloadaccess.k8s.io`) | The grant must be enforced by apiserver authorization and the pod subresource path, which only exist in-tree. | A CRD plus an external webhook cannot stop a stream that is already open and cannot see the stream, and it adds a fail-open dependency (A3, FR-020). |
| Second authorizer in the apiserver chain | Standing RBAC must not change (FR-041), so the grant must add permission without touching RBAC. | Generating RBAC bindings per request would need RBAC writes per approval, would not expire on its own, and would fail the "current state" rule (FR-021). |
| Stream registry plus recording tee in the pod subresource path | FR-020 requires closing open sessions in 30 seconds and FR-027 requires recording. Both need the stream bytes at the apiserver. | Relying on kubelet alone cannot tie a stream to a request or record it at the apiserver. |
| Controller in kube-controller-manager | Lapse, expiry-as-state, escalation timers, retention, and webhook fan-out need a reconciler that runs without a user request. | Doing timers inside the apiserver REST path would not fire without traffic. |
| Dedicated PSA-exempt system namespace for node debug pods | A17 requires restricted PSA to admit node debug, without weakening it for ordinary workloads. | Admitting host-level pods in the requester's namespace would weaken Pod Security for every workload in that namespace. |
