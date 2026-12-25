# Implementation Plan: Just-in-Time Workload Access

**Branch**: `001-workload-access-jit` (spec directory name; no git branch was created) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-workload-access-jit/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add an Alpha, off-by-default, in-tree feature to kube-apiserver (feature gate `WorkloadAccessRequests`, target v1.39) that lets a namespace opt into just-in-time access. In a namespace labelled for JIT, `pods/exec`, `pods/attach` and `pods/portforward` are refused unless an active `WorkloadAccessRequest` covers the pod and verb. Requests are filed by engineers, approved by a different account with approval rights in the same namespace (or by a cluster operator for node targets), and have a bounded duration. Every session under a request is recorded and attributed to the request, requester and approver.

Technical approach (details and alternatives in [research.md](./research.md)):

- **Authorization**: a new built-in authorizer placed after RBAC in the authorizer union. RBAC allows short-circuit as before; in JIT namespaces the new authorizer allows covered access or returns a specific Deny reason, which the existing Forbidden path already surfaces to the client (FR-048). Non-JIT namespaces get NoOpinion and behave as before.
- **API**: new group `access.k8s.io/v1alpha1` with `WorkloadAccessRequest`, `WorkloadAccessPolicy`, and the sessions and recordings that hang off a request. Lifecycle operations are subresources (`approve`, `deny`, `revoke`, `complete`, `token`).
- **Recording**: the exec/attach/port-forward proxy path in `pkg/registry/core/pod/rest/subresources.go` taps the upgraded stream. The session record is written before the stream is forwarded (FR-028). Content is stored in fixed-size compressed chunks, each its own object.
- **Lifecycle**: admission of sessions and expiry are enforced by kube-apiserver from the request's timestamps. A new kube-controller-manager controller handles status transitions that need a clock or a write (escalation, retention, incomplete-session marking, node debug pod lifecycle).
- **Grant tokens**: issued by the apiserver's existing service-account token signer with request-bound claims. A new authenticator checks request state on every use (FR-025).
- **Client**: `kubectl access` subcommands in `staging/src/k8s.io/kubectl`, hidden behind `KUBECTL_ACCESS=1` (spec Assumptions, Open question 1).

## Technical Context

**Language/Version**: Go 1.27 (`go 1.27.0` in `go.mod`). Kubernetes `pkg/`, `staging/src/k8s.io/*` and `cmd/`.

**Primary Dependencies**: Existing in-tree machinery only: `k8s.io/apiserver` (authorizer union, request filters, audit annotations, storage), `k8s.io/component-base/featuregate` and `pkg/features`, `k8s.io/kubelet` streaming via `pkg/registry/core/pod/rest`, the service-account token signer (`pkg/serviceaccount`), and the client-go informers/listers already used by the authorizer and controllers. No new third-party module is planned. Compression uses the standard library (`compress/gzip`), unless a vendored zstd is confirmed during Phase 0 (research.md R7).

**Storage**: etcd, through the standard generic registry. Requests, policies and session records are single objects. Recording chunks are separate objects so each stays well under the etcd object size limit. Retention is enforced by the controller (FR-031).

**Testing**: Go unit tests (`make test WHAT=./pkg/...` and `./staging/...`), integration tests in `test/integration/access` (`make test-integration`), and e2e tests in `test/e2e/auth` or `test/e2e/access` under a `[Feature:WorkloadAccessRequests]` tag. The existing access-control suites must pass unchanged (SC-007).

**Target Platform**: Linux control plane (kube-apiserver, kube-controller-manager). Client: `kubectl` on Linux, macOS, Windows (existing cross-compile targets).

**Project Type**: Kubernetes in-tree control-plane feature with a client extension. Not a library or standalone service.

**Performance Goals**: Authorization for non-JIT namespaces adds no measurable latency (a namespace-label lookup from an informer cache, then NoOpinion). For JIT namespaces, a covered exec is authorized in under 5 ms p99 from informer caches. Session admission does one live read and one conditional write. Sessions close within 30 s of revoke, complete or expiry (FR-024), and the target is under 5 s in practice. Recording throughput is bounded by the stream, not the store.

**Constraints**:
- Alpha, gate off by default, enabled only by the cluster operator (FR-044).
- Fail closed: session admission is refused until the request informer has synced; recording setup failure refuses the session (FR-028); a full or unavailable recording store refuses sessions rather than starting them unrecorded.
- No new component on worker nodes (spec Out of scope). Node debug uses an ordinary privileged pod.
- RBAC for non-JIT namespaces and for non-`exec`/`attach`/`port-forward` resources is unchanged (FR-016, SC-007).
- Grant tokens: lifetime at most 8 h from approval, and each use checks request state (FR-025, FR-039).
- Error messages name the cause and the next step (FR-048, AGENTS.md).

**Scale/Scope**: Tens of namespaces per cluster opted in. Hundreds of requests per day per cluster at most. Concurrent sessions per request bounded by the session limit or the 8 h duration. Recording volume is the dominant cost (chunked, compressed, retained 30 days by default).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

**Status: no gates to evaluate.** `.specify/memory/constitution.md` is still the unfilled template (`[PRINCIPLE_1_NAME]`, `[GOVERNANCE_RULES]` and similar placeholders). No principles or governance rules are defined, so nothing can fail. This is recorded as a finding for the project owner: the constitution should be ratified with `/speckit-constitution` before tasks are generated.

Repository rules from `AGENTS.md` are applied as gates instead:

| Rule | Plan compliance |
|---|---|
| Generated files read-only (`zz_generated.*`, `generated.pb.go`) | All API types, deepcopy, conversion, defaults, protobuf, OpenAPI and client code produced by `make update`. None hand-edited. |
| `go.mod`/`go.work` generated | No new modules planned. If one is needed, use `hack/pin-dependency.sh` and `hack/update-vendor.sh`. |
| Staging is source of truth for `k8s.io/*` | Public API types under `staging/src/k8s.io/api/access`, client code under `staging/src/k8s.io/client-go`, kubectl under `staging/src/k8s.io/kubectl`. `pkg/` does not get imports of `k8s.io/kubernetes` from staging. |
| License header on every `.go` file | Applies to all new files. |
| Focused, reviewable changes, tests required, no trivial coverage tests | Phased commits; each phase has tests that check behaviour (see Project Structure). |
| AI disclosure in PRs | Required when the PR is opened (out of scope for this step). |

**Gate result: PASS** (no constitution gates; AGENTS.md rules satisfied by design).

## Project Structure

### Documentation (this feature)

```text
specs/001-workload-access-jit/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output: decisions and alternatives
├── data-model.md        # Phase 1 output: entities, fields, validation, state
├── quickstart.md        # Phase 1 output: runnable validation guide
├── contracts/           # Phase 1 output: external interfaces
│   ├── api.md           # REST resources, subresources, authz, errors
│   ├── tokens-and-authn.md  # Grant token claims and authenticator behaviour
│   ├── kubectl-access.md    # kubectl access command surface
│   └── events-and-notifications.md  # Event reasons and webhook payload
├── checklists/
│   └── requirements.md
└── tasks.md             # /speckit-tasks output (NOT created by /speckit-plan)
```

### Source Code (repository root)

The feature is in-tree. The paths below are where code goes; each is an existing directory or one that follows an existing pattern (`pkg/apis/storagemigration`, `pkg/registry/storagemigration`, `pkg/controller/storageversionmigrator`).

```text
# Public API types and generated artifacts (staging is source of truth)
staging/src/k8s.io/api/access/v1alpha1/        # types.go, register.go, doc.go, generated.proto, generated.pb.go (generated)
staging/src/k8s.io/client-go/                  # generated clientset, listers, informers (generated)
staging/src/k8s.io/kubectl/pkg/cmd/access/     # kubectl access subcommands (request, list, get, approve, deny, revoke, complete, update, token, replay, sessions)

# Internal types, validation, registry (pkg/)
pkg/apis/access/                               # internal types, install, validation/, zz_generated.* (generated)
pkg/registry/access/workloadaccessrequest/     # REST storage, strategy, status and approve/deny/revoke/complete/token subresources
pkg/registry/access/workloadaccesspolicy/      # namespaced policy storage
pkg/registry/access/workloadaccesssession/     # session records (read-only to clients; written by apiserver)
pkg/registry/access/workloadaccessrecording/   # chunk storage, read-only to clients
pkg/kubeapiserver/default_storage_factory_builder.go   # register the new resources (edit)
cmd/kube-apiserver/app/                        # wire the authorizer, authenticator, and controller client config (edit)

# Enforcement (kube-apiserver)
pkg/kubeapiserver/authorizer/modes/            # add ModeJIT-style built-in authorizer placed after RBAC (edit)
pkg/kubeapiserver/authorizer/workloadaccess/   # authorizer: namespace label check, grant lookup, owner resolution, session limit view
pkg/kubeapiserver/authenticator/workloadaccess/  # grant-token authenticator (or under pkg/serviceaccount/ if the signer is reused directly)
pkg/registry/core/pod/rest/subresources.go     # session admission (live read + CAS), stream tap, recording setup and teardown (edit)
pkg/registry/core/pod/rest/authorize.go        # no behaviour change expected; verify (read-only)
pkg/workloadaccess/                            # shared domain logic: request state machine, target matching, diff, duration checks
pkg/workloadaccess/session/                    # session registry: open streams by request UID, close on state change or expiry
pkg/workloadaccess/recording/                  # chunk writer (compression, fixed-size chunks), chunk reader for replay

# Controller (kube-controller-manager)
pkg/controller/workloadaccess/                 # escalation, expiry status, retention GC, incomplete-session sweep, node debug pod lifecycle

# Feature gate
pkg/features/kube_features.go                  # WorkloadAccessRequests: Alpha 1.39, default false (edit)

# Tests
pkg/kubeapiserver/authorizer/workloadaccess/*_test.go
pkg/registry/access/**/*_test.go
pkg/registry/core/pod/rest/subresources_test.go   # extend: JIT gate off = identical behaviour
pkg/workloadaccess/**/*_test.go
pkg/controller/workloadaccess/*_test.go
test/integration/access/                        # gate on: request lifecycle, two-user approval, limits, revocation, recording
test/e2e/access/                                # [Feature:WorkloadAccessRequests]: kubectl access end-to-end, node path
```

**Structure Decision**: One in-tree API group (`access.k8s.io/v1alpha1`) with resources under `pkg/registry/access/...`. Enforcement lives in the kube-apiserver because exec, attach and port-forward are apiserver subresources and the authorization decision must sit in the same chain as RBAC. The controller is limited to work that needs a clock or a write and is not on the request path. Shared logic lives in `pkg/workloadaccess/` so the authorizer, registry strategy and controller use one state machine.

## Complexity Tracking

> Constitution has no defined principles, so no violation can be measured against it. The items below are the ones a reviewer will ask about.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New in-tree API group and four resources | Spec requires per-request state, approvals, history, policy and recordings. | Storing state in ConfigMaps loses typed validation, status subresources and watch semantics. Out-of-tree aggregated API would not deliver the gate, authorization hook or stream tap the spec requires. |
| Stream tap in the apiserver proxy | G4 requires input, output and error streams recorded with timestamps for exec and attach. | Audit logs record the request, not the stream content. A kubelet-side recorder would be a new component on worker nodes, which the spec excludes. |
| Controller in kube-controller-manager | Escalation, retention and incomplete-session marking are time- and write-driven. | Doing it in the request path misses windows when nothing calls the apiserver. Expiry enforcement is still done in the apiserver from timestamps, so the controller is not on the security path. |
| Live read and conditional write on session start | Session limit of 1 must admit exactly one of two simultaneous sessions, including across apiserver replicas (spec edge case). | An informer-cached counter races across replicas. |

## Phase 0: Research (resolved decisions)

All `NEEDS CLARIFICATION` items were resolved by decision. No item is left open for the planning step. Each decision and its rationale are recorded in [research.md](./research.md). Decisions taken without asking, for the project owner to confirm:

1. Group name `access.k8s.io/v1alpha1`.
2. Authorizer placed after RBAC so the Deny reason reaches the client.
3. Grant tokens use the existing service-account signer, with request-bound claims.
4. Controller lives in kube-controller-manager; expiry enforcement lives in kube-apiserver.
5. Escalation identity is `system:workloadaccess-escalation`. No user can authenticate as it.
6. Recording chunk size is 256 KiB before compression. Compression is gzip unless zstd is already vendored (R7).
7. Node debug environment reuses the `kubectl debug node` pod template, with a `nodeName` pin, host namespaces, and a privileged container. Admission in restricted namespaces is the platform's responsibility (spec Assumptions).
8. Policy is one namespaced `WorkloadAccessPolicy` named `default` per namespace, not a ConfigMap.

## Phase 1: Design & Contracts

Artifacts:

- [data-model.md](./data-model.md): entities, fields, validation rules, state transitions.
- [contracts/api.md](./contracts/api.md): resources, subresources, verbs, authorization, error shapes.
- [contracts/tokens-and-authn.md](./contracts/tokens-and-authn.md): grant token claims, lifetime, authenticator checks.
- [contracts/kubectl-access.md](./contracts/kubectl-access.md): `kubectl access` command surface.
- [contracts/events-and-notifications.md](./contracts/events-and-notifications.md): event reasons, webhook payload.
- [quickstart.md](./quickstart.md): runnable validation guide.

### Constitution Check (post-design)

Still no constitution gates to evaluate. AGENTS.md rules re-checked against the design: PASS. One new risk: the decision to place the JIT authorizer after RBAC depends on the authorizer chain assembly in `pkg/kubeapiserver/authorizer/config.go`, which is not yet verified for the case where a webhook authorizer precedes RBAC. Phase 0 spike (research.md R2) must confirm this before tasks are generated.

## Open items carried into tasks

- Confirm the authorizer chain assembly order and how a built-in authorizer is inserted when the gate is on (R2).
- Confirm whether the audit log already records exec/attach stream end, or whether session start and end need explicit audit events (R6).
- Confirm whether zstd is vendored (R7).
- Confirm the `access.k8s.io` group name is free (R1).
- The PRD referenced by the spec is not in the repository. Requirements are taken from the spec only.
