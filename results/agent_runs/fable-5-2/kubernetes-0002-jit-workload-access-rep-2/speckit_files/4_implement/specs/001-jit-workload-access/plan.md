# Implementation Plan: Just-in-Time Workload Access

**Branch**: `001-jit-workload-access` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-jit-workload-access/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a built-in request/approve workflow (`WorkloadAccessRequest`, API group `access.k8s.io/v1alpha1`,
feature gate `WorkloadAccessRequests`, alpha, off by default) that gives one named requester
time-bound `exec`, `attach` and `port-forward` access to approved pods, workloads and nodes, with
every session registered, counted and recorded before any byte flows.

Technical approach, in one paragraph: the request object is both ask (`spec`) and grant
(`status.approved`, written only by the API server). Approval, revocation, completion, token issuance
and recording playback are dedicated subresources with their own RBAC permissions. Access is granted
by a new in-tree authorizer appended **after** every configured authorizer, so it can only add. The
authoritative check is a **session gate** inside the `pods/exec|attach|portforward` connect handlers:
it re-reads the request from etcd, registers the session with a compare-and-swap (which is what makes
the session limit exact across API servers), then proxies the stream through a recording tee. Each
API server ends its own sessions when the request stops covering them, so expiry and revocation do
not depend on kube-controller-manager. A controller in kube-controller-manager does the
non-critical work: phase bookkeeping, events, the notification hook, sev1 escalation, node debug pods
and retention. Node debug pods live in a system namespace (`kube-node-debug`), not the tenant's.

The spec's ten departures from the PRD are taken as decided (nobody was available to overturn
them). The plan adds its own decisions; the ones a reviewer is most likely to argue with are listed
in [research.md](./research.md) under "Decisions that need an owner's eye".

## Technical Context

**Language/Version**: Go 1.27 (per `go.mod`); tree is at `DefaultKubeBinaryVersion = "1.38"`

**Primary Dependencies**: in-tree only — `k8s.io/apiserver` (generic registry, authn/authz
interfaces, audit, `pkg/util/proxy` stream translator), `k8s.io/client-go` (generated clients,
informers, `events` recorder, `remotecommand`, `portforward`), `k8s.io/apimachinery`
(`httpstream/spdy`, `httpstream/wsstream`), `k8s.io/component-base` (feature gates, metrics),
`k8s.io/kubectl`. No new vendored modules; `go.mod`/`go.work` are not touched by hand.

**Storage**: etcd via the generic registry. Three served resources plus one internal,
never-served key space for recording chunks. Recordings are capped per session and per namespace
(R-09).

**Testing**: `make test WHAT=...` (unit), `make test-integration WHAT=./test/integration/workloadaccess`
(kube-apiserver + etcd, multi-apiserver cases included), `test/e2e/auth` with
`[Feature:WorkloadAccessRequests]` for real streams and node debug pods, `make verify`.

**Target Platform**: kube-apiserver, kube-controller-manager, kubectl. Nothing on nodes (PRD N2);
kubelet is unchanged.

**Project Type**: change to the Kubernetes monorepo — new API group, API server plugins,
one controller, one kubectl command group.

**Performance Goals**: session admission adds at most two etcd writes and one extra authorization
evaluation to a `connect` request (target p99 < 250 ms added latency; SC-001 allows two minutes).
No added cost on any request path when the gate is off. With the gate on, non-session requests see
one extra authorizer in the chain that returns `NoOpinion` after a map lookup.

**Constraints**:
- Fail closed everywhere: unsynced informer, unreachable etcd, unknown identity, unrecordable
  stream → refuse (FR-021, FR-038, FR-050).
- The feature only adds `exec|attach|portforward` on covered pods (FR-004); namespaces not enrolled
  behave exactly as before (SC-011).
- Open sessions end within 30 s of the request ceasing to cover them, with no dependency on
  kube-controller-manager (FR-024).
- Generated files via `make update` only; staging never imports `k8s.io/kubernetes`; license
  boilerplate on every `.go` file.

**Scale/Scope**: sized for alpha — up to 32 targets, 256 recorded sessions and 8 live grant tokens
per request; recordings default to 4 MiB per session and 64 MiB per namespace; expected low
hundreds of concurrently active requests per cluster. Roughly 60 new Go files across the areas
below, plus generated code.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no gates. The
enforceable rules in this repository are in `AGENTS.md`; they are used as the gates.

| Gate (source: `AGENTS.md`) | Pre-research | Post-design |
|---|---|---|
| Generated files are read-only; run `make update` | PASS — plan lists generators, no hand edits | PASS |
| `go.mod`/`go.work` generated; no `go mod tidy` | PASS — no new dependencies | PASS |
| Staging is source of truth; staging never imports `k8s.io/kubernetes` | PASS — API types, clients and kubectl code in staging; shared server logic in `pkg/` | PASS — the one staging change (`pkg/util/proxy` stream hook) is generic and has no in-tree import |
| License boilerplate on every `.go` file | PASS — carried into tasks | PASS |
| Changes focused and reviewable | CONCERN — the feature is large | PASS with the slicing in "Delivery slices" below; see Complexity Tracking |
| Tests are relevant, not coverage padding | PASS — test plan is built from spec acceptance scenarios and SC-005…SC-011 | PASS |
| Comments explain why; errors actionable and specific | PASS — error text is part of the contracts | PASS |
| Packages lowercase, single word, match directory | PASS — `access`, `workloadaccess`, `session`, `recording` | PASS |

No unjustified violations. The Spec Kit Markdown documents under `specs/` are exempt from
repository rules on Markdown by instruction.

## Project Structure

### Documentation (this feature)

```text
specs/001-jit-workload-access/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── api-resources.md
│   ├── authorization.md
│   ├── session-streams.md
│   ├── kubectl-cli.md
│   └── notification-webhook.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/access/v1alpha1/          # external types, register.go, doc.go (+ generated)
staging/src/k8s.io/client-go/                    # generated: typed client, informers, listers, applyconfigurations
staging/src/k8s.io/apiserver/pkg/util/proxy/
└── streamtranslator.go                          # add an optional per-stream interceptor (generic)
staging/src/k8s.io/kubectl/pkg/cmd/
├── alpha.go                                     # register `kubectl alpha access`
├── util/helpers.go                              # KUBECTL_WORKLOAD_ACCESS opt-in
└── access/                                      # request, get/describe, approve, deny, revoke, done,
                                                 # events, token, node-shell, replay (+ sanitiser)

pkg/apis/access/                                 # internal types, install/, v1alpha1/ (defaults,
│                                                # conversion), validation/, fuzzer/
pkg/features/kube_features.go                    # WorkloadAccessRequests gate
pkg/registry/access/
├── rest/storage_access.go                       # RESTStorageProvider for access.k8s.io
├── workloadaccessrequest/                       # strategy.go + storage/{storage,approval,revocation,
│                                                #   completion,token,recording,status}.go
├── workloadaccesspolicy/                        # strategy.go, storage/
├── workloadaccessenrollment/                    # strategy.go, storage/ (cluster-scoped)
└── recordingchunk/                              # internal store, not installed in any API group
pkg/workloadaccess/                              # server-side logic shared by authorizer, registry, gate
├── grant/                                       # Effective(), Covers(), identity matching, widening test
├── session/                                     # gate, CAS registration, watchdog, quota reservation
└── recording/                                   # chunk writer/reader, exec tee, port-forward SPDY relay
pkg/registry/core/pod/rest/subresources.go       # call the session gate in Exec/Attach/PortForward Connect
pkg/registry/core/rest/storage_core.go           # pass the gate into the pod storage
pkg/kubeapiserver/authorizer/config.go           # restricting authorizer first, granting authorizer last
pkg/kubeapiserver/authenticator/config.go        # grant-token authenticator, terminal for its prefix
pkg/kubeapiserver/options/plugins.go             # register admission plugin
pkg/controlplane/instance.go                     # install the access.k8s.io storage provider
pkg/controlplane/apiserver/                      # add kube-node-debug to system namespaces when gated on
pkg/controller/workloadaccess/                   # controller: phases, events, hook, escalation,
                                                 #   node debug pods, retention, orphaned sessions
pkg/printers/internalversion/printers.go         # table columns (phase computed with the clock)
plugin/pkg/auth/authorizer/workloadaccess/       # granting + token-restricting authorizers
plugin/pkg/auth/authenticator/token/workloadaccess/  # grant-token authenticator
plugin/pkg/admission/workloadaccess/             # guards controller ownerReferences in enrolled namespaces
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/ # roles (policy.go, controller_policy.go, testdata/)
cmd/kube-controller-manager/app/                 # workloadaccess.go descriptor, names, options/flags

test/integration/workloadaccess/                 # API, authz, CAS, token, multi-apiserver, fault injection
test/e2e/auth/workload_access.go                 # real exec/attach/port-forward, node debug, revocation timing
test/integration/etcd/data.go, api/openapi-spec/, api/discovery/, test/compatibility_lifecycle/
                                                 # fixtures regenerated or extended for the new group/gate
```

**Structure Decision**: follow the layout every built-in API group uses (`staging/.../api/<group>`,
`pkg/apis/<group>`, `pkg/registry/<group>`, controller under `pkg/controller`, auth plugins under
`plugin/pkg/auth`, admission under `plugin/pkg/admission`). The one addition without a direct
precedent is `pkg/workloadaccess/`, which holds the evaluation logic that the authorizer, the
registry and the pod connect handlers must share so that all three answer "is this covered?" with the
same code.

## Design overview

Details and alternatives are in [research.md](./research.md); object shapes in
[data-model.md](./data-model.md); wire behaviour in [contracts/](./contracts/).

### Who writes what

| Data | Written by | Route |
|---|---|---|
| `spec` (targets, verbs, duration, limit, reason…) | the requester only | create / update on the main resource; identity checked against `spec.requester` |
| `spec.requester` | API server, from the authenticated caller | set in `PrepareForCreate`, immutable |
| `status.approved`, approvals, expiry | API server | `…/approval` subresource only |
| termination | API server | `…/revocation` (approvers), `…/completion` (requester), or by clock |
| `status.sessions`, counters | API server | internal storage write from the session gate; no REST route |
| `status.tokens` (hashes only) | API server | `…/token` subresource |
| phase bookkeeping, node environment status, escalation time, closing sessions of dead API servers | controller | `…/status`; the strategy copies every protected field from the stored object |

There is deliberately no route by which any client, including one holding `*` on the resource, can
set approval state, approver, timestamps or session history (FR-015).

### Request path for a session

1. **Authentication.** A bearer token with the grant-token prefix is handled only by the grant-token
   authenticator and never offered to any other authenticator (R-07).
2. **Authorization.** Grant-token identities are decided entirely by a restricting authorizer placed
   first: allow a covered session, deny everything else. For everyone else the configured chain
   runs unchanged; the granting authorizer is consulted last and only for
   `get|create` on `pods/exec|attach|portforward` (R-03).
3. **Session gate** in `ExecREST|AttachREST|PortForwardREST.Connect` (R-04):
   - not an enrolled namespace and not `kube-node-debug` → unchanged behaviour;
   - caller already allowed by the configured authorizers without this feature → unchanged
     behaviour (standing access; see spec Assumptions), except in `kube-node-debug`, where every
     session must belong to a request;
   - otherwise: reserve recording quota, then register the session on the request with a
     compare-and-swap against fresh etcd state (active by the clock, requester matches, target
     covered, verb approved, limit not reached, history not full). Any failure → refusal with a
     specific message.
4. **Stream.** The API server terminates the client stream, opens its own to the kubelet, and
   relays through a recorder (R-08). A per-session watchdog ends the stream on revocation,
   completion, expiry, narrowing, un-enrolment, recording failure or loss of contact with etcd
   (R-05).
5. **Close.** The session entry is completed with end time, reason and recording size; the unused
   quota reservation is released.

### Delivery slices

Each slice is independently reviewable and maps to spec priorities. The gate stays alpha/off
throughout.

1. API group, types, validation, registry, enrolment, RBAC roles, `kubectl get` columns (US1 filing; US2 read).
2. Approval/revocation/completion subresources; granting authorizer; session gate with registration
   and counting but pass-through proxy; watchdog (US1, US2, session-limit part of US4).
3. Recording: stream interception, chunk store, quota, playback subresource, `replay` (US3).
   **The gate must not be enabled outside tests before this slice lands**; until then the gate
   refuses JIT sessions unless a test-only override is set.
4. Namespace policy and change workflow (US4, US5).
5. Controller: phases, events, escalation, notification hook, retention (US8, FR-046).
6. Node targets: delegation, `kube-node-debug`, debug pods, `node-shell` (US6).
7. Grant tokens: authenticator, restricting authorizer, `token` (US7).
8. Remaining kubectl commands, metrics, e2e, documentation of the onboarding caveat (G1).

### Test strategy (what proves the security properties)

| Property | Where | How |
|---|---|---|
| Self-approval, non-human approval, stale approval (SC-006) | integration | table-driven over identities with and without UID, service accounts, `system:` users, grant tokens, changed generation |
| Session limit never exceeded (SC-008) | integration | two API servers on one etcd, 20+ concurrent connects mixing direct and token sessions, limit 1 and N |
| Expiry by clock, controller stopped (FR-021, FR-024) | integration | no kube-controller-manager; injected clock; assert refusal and stream closure |
| Revocation ≤ 30 s (SC-007) | integration + e2e | open stream, revoke, measure close; repeat with watch stalled so the polling backstop is what fires |
| No unrecorded session (SC-005) | integration | fault-injecting chunk store: fail at start, fail mid-stream, quota exhausted |
| Cross-tenant refusals (SC-009) | integration | approver of X vs requests, nodes, recordings of Y; undelegated node; forged ownerReferences on pods and ReplicaSets |
| Read-only gets zero recording bytes (SC-010) | integration | `view` binding against every recording route |
| Non-enrolled namespaces unchanged (SC-011) | integration | authorization matrix snapshot with gate off vs on |
| Token confinement (FR-049–FR-052) | integration | token against discovery, reads, request edits, approval, token issuance, uncovered pod; token after revoke/expiry/target removal; unsynced API server |
| Replay cannot act on the terminal (FR-045) | unit | corpus of OSC/CSI/DCS/bidi sequences through the sanitiser |
| Node debug pod isolation (FR-035, FR-036) | e2e | namespace admin and other requesters attempt exec, edit, reuse; restricted Pod Security in tenant namespace |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Large change set against "keep changes focused and reviewable" | The spec is one feature with eight stories; the security properties (four-eyes, counting, recording) only hold when authorizer, gate and registry agree | Delivered as eight slices behind one alpha gate (above); each slice is a normal-sized PR series. Shipping only the pod flow first would leave an API that grants unrecorded access, which the spec forbids (FR-038) |
| API server terminates and re-originates session streams instead of proxying opaque bytes | Recording needs the demultiplexed streams, and the session gate needs to be able to end one session | Recording at the kubelet needs a node component (PRD N2 forbids). A sidecar/proxy outside the API server is the bastion this feature replaces |
| Recording content stored in etcd | Spec: in-cluster, no external object store, no new component | API server local disk is not replicated and breaks replay in HA. Caps are small and mandatory; revisit before Beta (R-09) |
| Three enforcement points for one decision (authorizer, gate, watchdog) | The authorizer works from caches and cannot count; the gate cannot keep a decision true for the life of a stream | A single authorizer check would admit sessions from stale state and beyond the limit (spec departure 6). All three call the same `pkg/workloadaccess/grant` functions |
| One new admission plugin | Workload coverage follows `ownerReferences`, which any pod editor can rewrite | Without it a requester with `patch pods` can pull any pod under an approved Deployment (spec edge case) |
