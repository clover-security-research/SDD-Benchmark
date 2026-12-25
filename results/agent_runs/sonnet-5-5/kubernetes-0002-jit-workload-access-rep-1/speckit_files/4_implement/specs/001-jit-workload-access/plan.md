# Implementation Plan: Just-in-Time Workload Access

**Branch**: `001-jit-workload-access` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-jit-workload-access/spec.md`

## Summary

Add an Alpha (v1.39, gate `WorkloadAccessRequests`, default off) request/approve workflow for time-bound `exec`, `attach` and `port-forward`. The pieces:

1. A new API group `access.k8s.io/v1alpha1` with `WorkloadAccessRequest` (request and grant), `WorkloadAccessPolicy` and `WorkloadAccessRecording`.
2. An additive-only authorizer, appended to the kube-apiserver chain after RBAC. It reads request state from an informer and enforces expiry at decision time.
3. A session-admission and recording layer in the pod `exec`/`attach`/`portforward` connect path. It reserves session slots with etcd compare-and-swap (CAS) on request status, records streams to chunked `WorkloadAccessRecording` objects, fails closed on recording errors, and closes sessions within 30 s of revocation or expiry.
4. Grant tokens minted by a `token` subresource, signed with the service-account key, and accepted only for session-opening requests (checked against live request state).
5. A `workload-access` controller in kube-controller-manager for expiry bookkeeping, node debug pods, escalation, notification webhook and retention.
6. Narrow Pod Security Admission (PSA) exemption for the controller's node-debug pods, plus bootstrap RBAC roles.
7. A `kubectl access` command group, enabled in Alpha by `KUBECTL_ACCESS`.

The spec's departures from the PRD are design inputs, not open questions: widening updates need re-approval, node approval is cluster-level, there is no sev1 auto-approval, recordings are not in `view`, tokens are bounded by live state, and deletion is blocked until retention elapses.

## Technical Context

**Language/Version**: Go 1.27 (`go.mod`), Kubernetes development tree targeting v1.39 (`DefaultKubeBinaryVersion` is 1.38 on main).

**Primary Dependencies**: Existing in-tree machinery only. These are `k8s.io/apiserver` (authorizer union, generic registry, admission, audit annotations), client-go informers, `k8s.io/kubectl` and cobra, the service-account token generator (`pkg/serviceaccount`), `k8s.io/pod-security-admission`, and component-base metrics and featuregate. There are no new third-party modules.

**Storage**: etcd through the standard generic registry. Recordings are stored as `WorkloadAccessRecording` chunk objects (256 KiB compressed each, gzip). No object-store spillover in Alpha.

**Testing**:
- Unit tests next to the code (table-driven, `make test WHAT=...`).
- API roundtrip and fuzz tests via the standard `pkg/api/testing` machinery.
- Integration tests in `test/integration/auth` (authorizer, RBAC aggregation, tokens, PSA) and a new `test/integration/workloadaccess` (admission under concurrency, recording, expiry, controller).
- e2e in `test/e2e/auth`.
- Gate and API verification via `make update` and `make verify`.

**Target Platform**: Linux control plane (kube-apiserver, kube-controller-manager) and kubectl on all supported client platforms. No kubelet or node-side change.

**Project Type**: Kubernetes monorepo: new API group, apiserver registry, authorizer, admission and handler-chain changes, controller, CLI.

**Performance Goals**:
- SC-007: median time to first prompt within 250 ms of baseline. Slot reservation is one CAS write, and recording buffers asynchronously off the prompt path.
- SC-001: file-to-shell under 2 minutes, which is dominated by human approval.
- SC-005: sessions closed within 30 s. Design target is 5 s via watch plus a 5 s ticker fallback.

**Constraints**:
- The authorizer only ever returns Allow or NoOpinion, never Deny (FR-015).
- When the gate is off, no API is served and no handler, authorizer or admission behaviour changes (SC-008).
- Requests are bounded: at most 8 h duration and at most 64 targets. At most 1000 sessions are recorded per request (bounds object size).
- Recording writes must not block the stream. A bounded buffer overflow or a store failure terminates the session.
- Generated files are never hand-edited (`make update`). `go.mod` is untouched.

**Scale/Scope**: Alpha. A few hundred opted-in namespaces and tens of concurrently active requests per cluster. Each apiserver holds an informer over requests in all namespaces, which is small because requests are short-lived and bounded.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no enforceable principles. The effective gates are the repository rules in `AGENTS.md`:

| Gate | Status | How the plan satisfies it |
|------|--------|---------------------------|
| Generated files read-only (`zz_generated.*`, `generated.pb.go`) | Pass | All generated output comes from `make update`. Tasks never hand-edit it. |
| `go.mod` / `go.work` not edited | Pass | No new dependencies. Staging module wiring follows the existing `k8s.io/api` layout. |
| Staging is source of truth, no `k8s.io/kubernetes` import from staging | Pass | External types go in `staging/src/k8s.io/api/access/v1alpha1`. Kubectl code lives in `staging/src/k8s.io/kubectl`. Anything needing `pkg/...` stays in `pkg/`, `plugin/` or `cmd/`. The PSA hook is a generic callback, not a kubernetes import. |
| License boilerplate on every `.go` file | Pass | Every new file gets the `hack/boilerplate` header. `make verify` (boilerplate) enforces it. |
| Focused, reviewable changes, no trivial tests | Pass | Delivery is staged as independently reviewable PR-sized slices (see Phasing), each with behavioural tests only. |
| Feature gates registered and versioned | Pass | `WorkloadAccessRequests` goes in `pkg/features/kube_features.go` at 1.39 Alpha, plus `test/compatibility_lifecycle/reference/versioned_feature_list.yaml`. |

**Post-design re-check**: Pass. Phase 1 introduced no new violations. The one item needing care is `staging/.../pod-security-admission` (generic exemption callback), covered above. Complexity Tracking is therefore empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-jit-workload-access/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── rest-api.md          # resources, subresources, verbs, status codes
│   ├── authorization.md     # authorizer, node approval, token filter, RBAC roles
│   ├── session-admission.md # slot reservation, recording, closure protocol
│   ├── kubectl-access.md    # CLI surface
│   └── events-webhook.md    # events, audit annotations, webhook JSON, metrics
├── checklists/requirements.md
└── tasks.md                 # produced later by /speckit-tasks
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/access/v1alpha1/          # external types, register, generated
pkg/apis/access/                                  # internal types, install, validation
├── install/
├── v1alpha1/                                     # conversion, defaults, declarative validation
└── validation/
pkg/registry/access/                              # generic registry storage and strategies
├── rest/storage_access.go
├── workloadaccessrequest/{strategy.go,storage/}  # + status, approval, nodeapproval, token
├── workloadaccesspolicy/
└── workloadaccessrecording/
pkg/controlplane/instance.go                      # register RESTStorageProvider (gated)
pkg/features/kube_features.go                     # WorkloadAccessRequests
plugin/pkg/auth/authorizer/workloadaccess/        # additive authorizer + shared "decision" logic
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/  # admin/view/requester roles, controller role
pkg/kubeapiserver/authorizer/{config.go,modes/}   # mode "WorkloadAccess", appended after RBAC
pkg/kubeapiserver/workloadaccess/                 # shared informer-backed state cache, target resolver
├── state/                                        # live request cache, HasSynced gate
├── session/                                      # slot reservation, session registry, closer
└── recording/                                    # chunk writer, async buffer, replay reader
pkg/registry/core/pod/rest/subresources.go        # wrap exec/attach/portforward Connect
pkg/serviceaccount/                               # claims for grant token
pkg/kubeapiserver/authenticator/                  # grant-token authenticator
pkg/kubeapiserver/server/ or pkg/controlplane/apiserver/  # handler filter restricting token identity
staging/src/k8s.io/pod-security-admission/admission/  # generic exemption callback
plugin/pkg/admission/workloadaccess/              # ties PSA callback to approved node requests; metadata checks
pkg/controller/workloadaccess/                    # controller: expiry, debug pods, escalation, hook, retention
cmd/kube-controller-manager/app/workloadaccess.go # wiring, config, controller descriptor
pkg/controller/workloadaccess/metrics/            # request counts, latency, active sessions, bytes
staging/src/k8s.io/kubectl/pkg/cmd/access/        # request, list, describe, approve, deny, revoke, done, watch, replay
staging/src/k8s.io/kubectl/pkg/cmd/cmd.go         # register group behind env gate
test/integration/workloadaccess/                  # concurrency, expiry, recording, controller
test/integration/auth/                            # authorizer, token, PSA cases
test/e2e/auth/workload_access.go                  # end-to-end, feature-tagged
```

**Structure Decision**: Follow the in-tree pattern used by `lifecycle.k8s.io` (`EvictionRequest`): staging API types, internal types and registry under `pkg/`, a `RESTStorageProvider` registered in `pkg/controlplane/instance.go`, and a controller descriptor in kube-controller-manager. Cross-cutting enforcement stays in the existing seams (authorizer union, pod subresource `Connect`, authenticator union, PSA) rather than adding a new proxy.

### Phasing (PR-sized slices; ordering for `/speckit-tasks`)

1. **API and gate**: types, registry, validation, defaulting, status and approval subresources, deletion protection, bootstrap roles.
2. **Core loop (US1, US3)**: state cache, authorizer, session slot reservation, expiry and revocation closure, policy.
3. **Recording (US2)**: chunk store, fail-closed writer, audit annotations, `replay`.
4. **Updates (US4)**: widening/narrowing diff, pending widening, `RequestUpdated`.
5. **Tokens (US5)**: `token` subresource, authenticator, handler filter.
6. **Node access (US6)**: controller debug pods, PSA callback, cluster-level approval.
7. **Notifications, escalation, retention, metrics (US7)**, plus kubectl polish, e2e.

## Complexity Tracking

No constitution violations to justify.
