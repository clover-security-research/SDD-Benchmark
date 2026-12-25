# Implementation Plan: Just-in-Time Workload Access

**Branch**: `001-jit-workload-access` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-jit-workload-access/spec.md`

## Summary

Add a new alpha API group `access.k8s.io/v1alpha1` (gate `WorkloadAccessRequests`) with
`WorkloadAccessRequest`, `WorkloadAccessPolicy` and `WorkloadAccessRecording`, and wire it into
the existing exec/attach/port-forward path:

- **Authorization**: a new, allow-only authorizer mode (`WorkloadAccess`) lets the requester pass
  the authz chain for covered pods. It is advisory; the authoritative decision is made at session
  admission (below). The same authorizer, placed first in the chain, confines credential-authenticated
  users to session operations.
- **Session admission** (authoritative, race-free): a `CONNECT` admission plugin on
  `pods/exec|attach|portforward` does a compare-and-swap on the request's `sessions` subresource.
  Limit check, session-ID allocation and recording-start happen in that one CAS on a quorum-read object.
- **Recording**: the API server brokers JIT sessions (terminates the client stream with
  `cri-streaming` server code, re-originates to the kubelet with `client-go/tools/remotecommand`),
  so stdin/stdout/stderr are separable. Chunks (≤256 KiB) are stored as `WorkloadAccessRecording`
  objects; writes are async but failure closes the session.
- **Live revocation**: each API server keeps an in-process session registry fed by an informer and local
  end-time timers, cancelling streams within 30 s without depending on the controller.
- **Approval**: `workloadaccessrequests/approval` subresource (CSR-approval style) enforcing different-UID,
  not-a-service-account, spec-hash freshness, and cluster-level approval for node targets. Effective
  access is `status.approved ∩ spec`, so reductions are immediate and expansions are inert until approved.
- **Controller** (`kube-controller-manager`): conditions, expiry bookkeeping, pending-expansion diffs,
  events/hook, sev1 escalation, node debug pods, retention GC.
- **Credentials**: `credential` subresource mints a signed token that only *identifies* (requester +
  request); it grants nothing by itself.
- **kubectl**: `kubectl access {request,list,describe,approve,deny,revoke,done,watch,replay,credential}`,
  behind `KUBECTL_ACCESS=1`.

## Technical Context

**Language/Version**: Go (toolchain from `go.mod`/`.go-version`), Kubernetes dev tree (alpha target v1.39)

**Primary Dependencies**: `k8s.io/apiserver` (registry, authorizer, admission), `k8s.io/client-go` (informers, `remotecommand`), `k8s.io/cri-streaming` (server-side stream protocols), `k8s.io/kubectl`, `k8s.io/component-base` (metrics, featuregate), existing codegen (`make update`)

**Storage**: etcd via the generic registry; recordings as API objects (encryption-at-rest follows the operator's resource config)

**Testing**: Go unit tests (`make test WHAT=...`), API roundtrip/fuzz and validation tests, `test/integration/workloadaccess` (multi-apiserver, apiserver + controller), kubectl unit tests, one alpha-gated e2e under `test/e2e/auth`

**Target Platform**: Linux control plane (kube-apiserver, kube-controller-manager), kubectl on all platforms

**Project Type**: Kubernetes core: new API group + registry + authorizer + admission + controller + kubectl plugin

**Performance Goals**: Session open overhead < 250 ms p95 (SC-009); 50 simultaneous attempts against limit N admit ≤ N (SC-005); open sessions closed ≤ 30 s (SC-003)

**Constraints**: Fail closed on unknown/stale state; additive only (FR-019); no node-side component; gate off ⇒ byte-identical behaviour (SC-006); generated files via `make update` only

**Scale/Scope**: Design target ≤ 1k requests/namespace-day, ≤ 500 concurrent recorded sessions per API server; recording defaults 64 MiB/session, 256 MiB/request (operator-configurable)

No NEEDS CLARIFICATION remain; decisions are in [research.md](./research.md).

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template, so it imposes no gates. The binding
rules are therefore taken from `AGENTS.md`, and checked instead:

| Rule | Status |
|------|--------|
| Generated files never hand-edited; use `make update` | Pass: types/conversion/deepcopy/client/openapi/validations all generated |
| No `go mod tidy`; use pin/update-vendor scripts | Pass: no new external deps planned (all in-tree staging) |
| Staging is source of truth, no `k8s.io/kubernetes` import from staging | Pass: API in `staging/src/k8s.io/api/access`, kubectl in staging, no reverse imports |
| License boilerplate on every `.go` | Pass: tasks must include it |
| Focused, reviewable changes; non-trivial tests only | Pass: delivery split into the phases below |
| Alpha gate, additive, off by default | Pass: FR-019/FR-041 |

Post-design re-check: still pass. One item to watch is the stream broker (new code in the API server's
hot path); it is isolated behind the gate and only used for sessions under a request.

## Project Structure

### Documentation (this feature)

```text
specs/001-jit-workload-access/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── rest-api.md
│   ├── authz-and-credential.md
│   ├── kubectl-access.md
│   └── events-and-hook.md
├── checklists/requirements.md
└── tasks.md              # created by /speckit-tasks
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/access/v1alpha1/            # public types (generated: deepcopy, proto, swagger)
staging/src/k8s.io/client-go/{kubernetes,listers,informers,applyconfigurations}/access/   # generated
staging/src/k8s.io/kubectl/pkg/cmd/access/         # kubectl access ... (gated by KUBECTL_ACCESS=1)
staging/src/k8s.io/apiserver/pkg/server/options/   # (only if a shared hook is needed for the stream broker)
pkg/apis/access/{,v1alpha1,validation,install}/    # internal types, defaults, validation, conversion
pkg/registry/access/{rest,workloadaccessrequest,workloadaccesspolicy,workloadaccessrecording}/
    # storage + strategies; approval/revoke/credential/sessions/replay subresources
pkg/registry/core/pod/rest/                        # hook: session broker for exec/attach/portforward when gated
pkg/kubeapiserver/authorizer/{config.go,modes/}    # new mode WorkloadAccess (+ ordering validation)
pkg/kubeapiserver/authenticator/                   # credential token authenticator
plugin/pkg/auth/authorizer/workloadaccess/         # allow-only authorizer + credential guard
plugin/pkg/admission/workloadaccess/               # CONNECT session admission, label protection, policy checks
plugin/pkg/admission/security/podsecurity/         # narrow exemption for the controller's debug pod
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/   # roles + testdata (cluster-roles.yaml, controller-roles.yaml)
pkg/controller/workloadaccess/                     # controller
pkg/workloadaccess/{session,recorder,hook}/        # session registry, recorder, notification hook (shared code)
cmd/kube-controller-manager/app/{workloadaccess.go,options/workloadaccesscontroller.go}
pkg/controlplane/apiserver/                        # storage provider registration, encryption-config check
pkg/features/kube_features.go                      # WorkloadAccessRequests (Alpha 1.39)
test/compatibility_lifecycle/reference/versioned_feature_list.yaml  # generated feature list
test/integration/workloadaccess/                   # integration tests
test/e2e/auth/workload_access.go                   # alpha-gated e2e
api/openapi-spec/, api/discovery/                  # generated
```

**Structure Decision**: Follow the `lifecycle` (EvictionRequest) precedent: public types in staging,
internal types/registry/controller in `pkg/`, controller registered through `controller_descriptor.go`,
and generated artifacts via `make update`. Cross-cutting runtime code (session registry, recorder)
lives in `pkg/workloadaccess` so the authorizer, admission plugin, pod REST hook and controller share it.

Suggested delivery order (each reviewable on its own): (1) API group + gate + storage + validation;
(2) approval/revoke/update semantics + controller bookkeeping; (3) authorizer + admission + session CAS;
(4) broker + recorder + replay + live revocation; (5) credentials; (6) RBAC roles + retention/delete
protection; (7) kubectl; (8) node debug pods + PSA exemption; (9) escalation, hook, metrics.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Stream broker instead of raw proxy for JIT sessions | Recording needs stdin/stdout/stderr separated with timestamps | Byte-tee of an upgraded connection can't separate channels for SPDY/WebSocket reliably |
| New authorizer mode + admission plugin (two enforcement points) | Authorizer is cacheable/fail-closed filter; admission is the authoritative, atomic decision | Authorizer alone cannot do atomic counting or hold the session handle |
| `WorkloadAccessRecording` as API objects | Gets RBAC, encryption, GC and audit for free; no node component | External storage is out of scope for Alpha |
