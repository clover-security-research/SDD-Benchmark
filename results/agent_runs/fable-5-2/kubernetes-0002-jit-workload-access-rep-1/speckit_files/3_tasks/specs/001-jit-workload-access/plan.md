# Implementation Plan: Just-in-Time Workload Access

**Branch**: `001-jit-workload-access` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-jit-workload-access/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Engineers file a `WorkloadAccessRequest` for pods, workloads or nodes; a different human approves it; the
requester then uses ordinary `kubectl exec|attach|port-forward` until the request expires or is revoked;
every session is recorded.

Technical approach (details and rejected alternatives in [research.md](./research.md)):

- New built-in API group `access.k8s.io/v1alpha1` behind feature gate `WorkloadAccessRequests` (R-1, R-18).
- Access is granted by a new `WorkloadAccess` authorization mode that must be last in the chain, so it only
  ever adds access and "allowed by this mode" means "no standing access" (R-2, R-3).
- The authorizer works from a cache and is only a pre-filter. The pod connect handlers then register the
  session with one etcd compare-and-swap on the request, which re-checks current state, enforces the
  session limit exactly, and assigns the session ID before any data flows (R-4).
- The requester writes `spec`; approvals write `status` grants; access decisions read only the grants.
  Reductions shrink the grant in the same write, increases wait for an approval bound to the reviewed
  generation (R-5).
- For these sessions the API server terminates the stream, records it into bounded chunk objects in etcd,
  and closes it on revocation, expiry, deletion or opt-out within 30 s (R-9, R-10).
- Grant credentials are opaque tokens with their own restricted identity, verified against the live
  request (R-8).
- Node targets need a cluster-operator `NodeAccessDelegation` and a separate `nodeapproval`; the debugging
  pod lives in a system namespace no namespace user can reach (R-7).
- A controller in kube-controller-manager handles expiry bookkeeping, node debugging pods, retention,
  events, notifications and `sev1` escalation — it never approves (R-14).

## Technical Context

**Language/Version**: Go 1.27 (per `go.mod`); tree at Kubernetes 1.38, feature targets 1.39 (R-18)

**Primary Dependencies**: In-tree only — `k8s.io/apiserver` (generic registry, authorizer/authenticator
interfaces, `pkg/util/proxy` stream translation), `k8s.io/client-go` (informers, `remotecommand`,
`portforward`), `k8s.io/apimachinery`, `k8s.io/component-base` (feature gates, metrics), `k8s.io/kubectl`.
No new vendored modules.

**Storage**: etcd through the generic registry: `workloadaccessrequests`, `workloadaccesspolicies`,
`nodeaccessdelegations`, and storage-only `workloadaccessrecordingchunks` (bounded: 4 MiB per session,
64 MiB per namespace, 512 MiB per cluster by default)

**Testing**: `go test` via `make test`; `make test-integration` (API server + etcd, two API servers on one
etcd for concurrency); ginkgo e2e in `test/e2e/auth`; `make verify` (R-19)

**Target Platform**: Kubernetes control plane (kube-apiserver, kube-controller-manager) and kubectl. No
node component (FR-066).

**Project Type**: Core feature of the Kubernetes monorepo: API group + API server extension + controller + CLI

**Performance Goals**: Session start adds one etcd write and up to four quorum reads; system share of
file-to-shell under 5 s (SC-001). Limit of N holds for ≥100 simultaneous attempts across API servers
(SC-005). Open sessions closed within 30 s of the request ending, new ones refused at once (SC-006).
Recording must not delay a healthy stream (FR-042).

**Constraints**: Off by default with no behavioural difference (FR-063). Never denies access held by other
means (FR-024). Refuses rather than allows when state cannot be confirmed (FR-029). Request object stays
well under the etcd object limit (≤256 sessions, ≤64 history entries, ≤32 targets). Generated files only via
`make update`; staging never imports `k8s.io/kubernetes`.

**Scale/Scope**: Tens of concurrent requests per namespace, hundreds per cluster; ≤256 sessions per
request. Roughly: 3 served kinds + 6 subresources, 1 authorizer mode, 1 authenticator, 1 session
broker/recorder, 1 controller, 12 kubectl subcommands.

No item is left as NEEDS CLARIFICATION; all were resolved in [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template — no principles have been ratified, so it
defines no gates. Rather than invent a constitution in this step, the gates below are taken from the
repository's binding instructions (`AGENTS.md`). Ratifying a constitution is a separate step
(`/speckit-constitution`); if one is ratified, this check must be re-run.

| Gate (source: `AGENTS.md`) | Pre-research | Post-design |
|---|---|---|
| Generated files are never hand-edited (`zz_generated.*`, `generated.pb.go`, OpenAPI, clients); run `make update` | PASS | PASS — the plan lists generated outputs as products of `make update` only |
| `go.mod`/`go.work` untouched by hand; no `go mod tidy` | PASS | PASS — no new dependencies |
| Staging is the source of truth for `k8s.io/*`; staging never imports `k8s.io/kubernetes` | PASS | PASS — versioned types, kubectl commands and the generic proxy helpers are in staging; everything importing `pkg/` stays outside it |
| Every `.go` file carries the boilerplate header | PASS | PASS — task-level requirement |
| Changes focused and reviewable | PASS with note | PASS with note — see Complexity Tracking; the work is cut into independently reviewable slices that follow the spec's story priorities |
| Relevant tests added, no trivial coverage tests | PASS | PASS — R-19; each data-model invariant and each measurable SC has a named test |
| Comments explain why; error messages specific and actionable | PASS | PASS — refusal texts are specified in [contracts/rest-api.md](./contracts/rest-api.md) (FR-067) |
| Packages lowercase, single word, match directory | PASS | PASS — `access`, `workloadaccess` |

Feature-specific gates derived from the spec's goals, checked against the design:

| Gate | Result |
|---|---|
| No path makes a request active or enlarges it without a human other than the requester (G2, SC-003) | PASS — grants are written only by `approval`/`nodeapproval` (R-5, R-11); `/status` cannot write them (R-16); the controller has no approving code path (R-14) |
| No session runs unrecorded or uncounted (G4, SC-004, SC-005) | PASS — registration CAS precedes the stream; the just-in-time path has no fallback to the plain proxy (R-3, R-4, R-9) |
| Nothing is allowed on stale or self-asserted state (G1, FR-029) | PASS — cache is a pre-filter only; credential carries no scope of its own (R-4, R-8) |
| A namespace admin cannot reach host level or another namespace (SC-007) | PASS — R-7 |
| Gate off ⇒ identical behaviour (SC-012) | PASS — R-18; verified by unchanged RBAC and etcd fixtures |

No unjustified violations. Gate result: **PASS**.

## Project Structure

### Documentation (this feature)

```text
specs/001-jit-workload-access/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── rest-api.md
│   ├── kubectl-cli.md
│   ├── recording-format.md
│   └── rbac-and-configuration.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

New (N) and modified (M) locations. Generated files are omitted; they come from `make update`.

```text
staging/src/k8s.io/api/access/v1alpha1/            N  versioned types, register.go, doc.go
staging/src/k8s.io/client-go/                      M  generated clientset, informers, listers, applyconfigurations
staging/src/k8s.io/apiserver/pkg/util/proxy/       M  export the pieces of streamtranslator/streamtunnel the
                                                      recorder needs (stream taps, terminated port-forward tunnel)
staging/src/k8s.io/kubectl/pkg/cmd/access/         N  `kubectl alpha access …` commands, replay player
staging/src/k8s.io/kubectl/pkg/cmd/alpha.go        M  register behind KUBECTL_WORKLOAD_ACCESS
staging/src/k8s.io/kubectl/pkg/cmd/util/helpers.go M  FeatureGate constant
staging/src/k8s.io/kubectl/pkg/describe/           M  describers for the new kinds

pkg/apis/access/                                   N  internal types, install/, v1alpha1/ (defaults, conversion),
                                                      validation/, fuzzer/
pkg/registry/access/
├── workloadaccessrequest/                         N  strategy.go (create/update/status/delete rules, grant shrink,
│   └── storage/                                      history), storage.go + approval, nodeapproval, revocation,
│                                                     completion, grantcredential, recording subresources
├── workloadaccesspolicy/                          N  strategy, storage
├── nodeaccessdelegation/                          N  strategy, storage
└── rest/                                          N  RESTStorageProvider (gated)
pkg/kubeapiserver/workloadaccess/                  N  shared by authorizer, authenticator and pod handlers:
├── decision/                                         context holder + filter
├── coverage/                                         target identity and ownership resolution (cache and live)
├── session/                                          broker: registration CAS, lifetime watch, end bookkeeping
├── recorder/                                         asciicast/port-forward encoders, chunk writer, bounds
└── credential/                                       token format, mint, verify
plugin/pkg/auth/authorizer/workloadaccess/         N  granting authorizer + grant-identity restricting authorizer
plugin/pkg/auth/authenticator/token/workloadaccess/ N grant-credential token authenticator
pkg/kubeapiserver/authorizer/{config.go,reload.go,modes/modes.go}  M  new mode, must-be-last validation
pkg/kubeapiserver/authenticator/config.go          M  install token authenticator when mode + gate are on
pkg/kubeapiserver/default_storage_factory_builder.go M  group resources
pkg/kubeapiserver/options/                         M  recording-bound flags, mode validation
pkg/registry/core/pod/rest/subresources.go         M  branch to the session broker when the holder is set
pkg/registry/core/pod/storage/                     M  pass the broker into Exec/Attach/PortForward REST
pkg/controlplane/instance.go                       M  storage provider, group version, system namespace
pkg/controlplane/apiserver/                        M  wrap BuildHandlerChainFunc with the decision filter; readiness
                                                      hook for the feature's informers
pkg/controlplane/controller/systemnamespaces/      M  labelled `kube-workload-access` namespace when gated on
cmd/kube-apiserver/app/aggregator.go               M  group priority
pkg/controller/workloadaccess/                     N  controller: expiry, pending timeout, node debugging pods,
                                                      interrupted sessions, retention, events, notifier, escalation
cmd/kube-controller-manager/app/                   M  controller descriptor (gated), options/flags
cmd/kube-controller-manager/names/                 M  controller name
pkg/features/kube_features.go                      M  WorkloadAccessRequests gate
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/   M  gated roles (policy.go, controller_policy.go) + fixtures
pkg/printers/internalversion/                      M  table columns for the new kinds
hack/lib/init.sh                                   M  group/version lists
api/, test/compatibility_lifecycle/reference/      M  via `make update` (OpenAPI, discovery, feature list)

test/integration/workloadaccess/                   N  lifecycle, refusals, HA concurrency, credentials, recording
test/integration/etcd/data.go                      M  storage fixtures for the new resources
test/e2e/auth/workload_access.go                   N  e2e with real kubelets (feature-gated)
```

**Structure Decision**: Follow the layout of the most recent in-tree API group (`lifecycle.k8s.io`):
versioned types in `staging/src/k8s.io/api`, internal types and validation in `pkg/apis`, storage in
`pkg/registry`, controller in `pkg/controller`, auth plugins in `plugin/pkg/auth`. The only new top-level
grouping is `pkg/kubeapiserver/workloadaccess`, which holds the logic the authorizer, the authenticator and
the pod connect handlers must share so that the cached and the authoritative checks cannot drift apart.

## Implementation Phases

Ordered so each slice is reviewable and testable alone; `/speckit-tasks` breaks them down.

1. **Foundation** — feature gate; API types, validation, defaults, generated code; registry for the three
   kinds with all write rules (requester-only update, grant shrink, history, final phases, policy and
   delegation checks, delete retention rule); gated RBAC roles. *Gate-off parity tests pass here.*
2. **Approve and use (US1, US2; P1)** — `approval`, `revocation`, `completion`; coverage resolver;
   `WorkloadAccess` authorizer + decision holder; session broker with the registration CAS and lifetime
   enforcement; minimal recorder so no session can exist unrecorded.
3. **Recording and review (US3; P1)** — full exec/attach/port-forward recording, bounds, `recording`
   subresource, retention and interrupted-session handling in the controller, audit annotations.
4. **Changes and limits (US4, US5; P2)** — pending-change diff, change approval, session-limit paths and
   the two-API-server concurrency test.
5. **Grant credentials (US6; P2)** — mint, authenticator, restricting authorizer, credential sessions.
6. **Node targets (US7; P3)** — `nodeapproval`, delegation checks, system namespace, debugging pod lifecycle.
7. **Operations (US8, US9; P3)** — policy tightening paths, opt-out, events, notifier, escalation, metrics.
8. **kubectl** — commands land alongside the phase whose API they drive; replay with phase 3.

## Risks

| Risk | Mitigation |
|---|---|
| D-1 to D-9 were never confirmed by the PRD owners (the spec asked for this before planning) | Plan follows the spec; each decision maps to isolated research items (see end of research.md) so a reversal is contained |
| Recordings in etcd | Hard bounds with conservative defaults; dedicated storage resource so operators can encrypt and relocate it; object store deferred to Beta |
| API server now terminates streams for these sessions (new data-path code, WebSocket-only in Alpha) | Reuse the existing translator/tunnel code; standing-access path untouched; SPDY-only clients get an explicit error |
| Request object contention (sessions, history and requester edits on one object) | All writers use `GuaranteedUpdate`; hard caps on list sizes; concurrency integration test |
| Authorizer ordering misconfiguration | Startup validation: gate required, mode must be last |
| Gate versioned 1.39 while the tree is 1.38 | Land after the 1.39 cycle opens (R-18) |
| Storage-only kind vs. `test/integration/etcd` expectations | Called out in R-9; resolve in the foundation phase |
| KEP/API review normally precedes a new built-in group | Outside this repository's scope; the plan's research and contracts are written to feed a KEP |

## Complexity Tracking

No constitution violations. The entries below justify size against the repository rule "keep changes
focused and reviewable".

| Item | Why Needed | Simpler Alternative Rejected Because |
|------|------------|--------------------------------------|
| New API group with three kinds | The request is the grant and must be enforced inside the API server; policy and node delegation have different writers (namespace admin vs. cluster operator) | One kind with embedded policy: a namespace admin could then edit delegation; CRD: cannot gate session open |
| Authorizer **and** in-handler registration | Authorizer is the only way to add access; only a storage transaction makes limits and liveness exact | Authorizer alone: decisions on cached state, limits racy (D-4, D-5) |
| API server terminates and records streams | Only place that sees every session without a node component (FR-066) | Kubelet/CRI recording: node change; client-side recording: not trustworthy |
| Separate grant-credential identity plus a restricting authorizer | Credential must be useless for anything but sessions (FR-050) regardless of the requester's roles | Authenticating as the requester: inherits all their permissions |
| System namespace for node debugging pods | FR-036/FR-037 without exempting any identity from pod security | Pod in the team namespace: reachable and copyable by the namespace admin |
