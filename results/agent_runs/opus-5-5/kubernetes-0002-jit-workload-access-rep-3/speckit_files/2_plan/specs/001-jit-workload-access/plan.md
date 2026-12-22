# Implementation Plan: Just-in-Time Workload Access (WorkloadAccessRequest)

**Branch**: `001-jit-workload-access` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/001-jit-workload-access/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a built-in, feature-gated (`WorkloadAccessRequests`, Alpha, off by default) request/approve workflow.
It grants time-bound `exec`, `attach` and `port-forward` to workloads in namespaces labelled
`access.k8s.io/mode=jit`, and node debug shells as an operator-approved special case. Every session is
recorded.

Technical approach (details in [research.md](./research.md)):

- New API group `access.k8s.io/v1alpha1` with `WorkloadAccessRequest` (request plus grant, with
  create-only `approve`/`deny`/`revoke`/`done`/`token` subresources), `WorkloadAccessRecording` (immutable
  256 KiB chunks) and `WorkloadAccessPolicy` (namespace singleton). Wiring follows the
  `lifecycle.k8s.io` group.
- A new allow-or-abstain **`WorkloadAccess` authorizer** (informer-backed, fails closed before sync) for
  `pods/exec|attach|portforward` only.
- An authoritative **session gate** in the pod streaming REST handlers. It does a consistent read and
  reserves the session slot through a CAS write in etcd, so session limits hold across API servers. It
  assigns a server-generated session ID, writes the first recording chunk before admitting the stream,
  and always terminates JIT streams at the apiserver so they can be recorded (stream translator observer,
  SPDY-terminating port-forward relay).
- A per-apiserver **SessionTracker** that closes open sessions within 30 s of revoke, expiry or narrowing.
- **Amendments**: `spec` is what the requester wants and `status.approvedScope` is what is in force.
  Narrowing applies at once (intersection), widening waits for approval, and approvals bind to
  `metadata.generation`.
- **Grant credentials**: JWTs signed with the SA signer under a reserved audience. They authenticate only
  pod streaming requests, are checked against live request state on each use, and carry none of the
  requester's other permissions.
- An admission plugin `WorkloadAccess` for policy enforcement, recording immutability and
  retention-protected deletion. Operator-only node approval through the cluster-scoped `nodetargets`
  `approve` permission.
- kube-controller-manager controllers for expiry, retention GC, sev1 escalation (never approves), the
  notification webhook, and node debug pods in the operator-owned `workload-access-system` namespace.
- `kubectl access` behind `KUBECTL_ACCESS=true`. Plain `kubectl exec/attach/port-forward` are unchanged.

## Technical Context

**Language/Version**: Go (the version pinned in `.go-version` / `go.mod` of this tree, Kubernetes 1.39 development cycle)

**Primary Dependencies**: In-tree only. `k8s.io/apiserver` (generic registry, authorizer and authenticator interfaces, `util/proxy` stream translator and tunneling), `k8s.io/apimachinery` (`httpstream/spdy`, `wsstream`), `k8s.io/client-go` (generated typed clients, informers, listers, events), `k8s.io/component-base` (feature gates, metrics), `k8s.io/kubectl`, `pkg/serviceaccount` (JWT signing), code-generator and declarative validation via `make update`. No new third-party modules.

**Storage**: etcd through the generic registry (`pkg/registry/access/...`). Recordings are stored as chunked API objects. Session reservation uses `storage.Interface.GuaranteedUpdate` (CAS).

**Testing**: `go test` through `make test` (unit), `make test-integration` (`test/integration/workloadaccess`, multi-apiserver with a shared etcd), e2e in `test/e2e/auth` tagged `[Feature:WorkloadAccessRequests]`, and `make verify` (codegen, API lint, feature-gate lists, RBAC golden files).

**Target Platform**: Linux control plane (kube-apiserver, kube-controller-manager). kubectl on all supported OSes. No kubelet or node changes.

**Project Type**: Additions to an existing distributed system: a new built-in API group, an authorizer, an authenticator, an admission plugin, controllers and a CLI subcommand inside the Kubernetes monorepo.

**Performance Goals**: The system adds < 10 s between approval and a usable session (SC-001); in practice it adds about one informer propagation (< 1 s) and one CAS write. Session admission overhead is about 2 etcd writes (reservation plus header chunk). The authorizer's no-opinion path is O(1) for non-streaming requests, with no allocations on the hot path. Recording throughput is bounded by the existing per-connection bandwidth limit, with flushes every 256 KiB or 5 s.

**Constraints**: Fail closed everywhere (stale cache, gate skew, storage errors). Close sessions within 30 s of a state change, and remove debug pods within 60 s. Chunks ≤ 256 KiB (etcd request limit 1.5 MiB). ≤ 256 sessions per request. Recording buffer abort at 60 s or 8 MiB. The authorizer never denies and only allows the three streaming subresources. Non-JIT namespaces behave exactly as before. Follow AGENTS.md (no hand-edited generated files, staging as source of truth, boilerplate, no `go mod tidy`).

**Scale/Scope**: Alpha design-partner scale: thousands of requests per cluster, up to about 50 concurrent sessions per request, 3+ HA apiservers. Code scope is about 15 packages plus generated code; see Project Structure.

All Technical Context unknowns are resolved in [research.md](./research.md) (R1–R20). No NEEDS CLARIFICATION remains.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template. As the spec's Assumptions say, the governing
constraints are the repository's `AGENTS.md` rules plus standard Kubernetes API and KEP conventions. Gates:

| # | Gate (source) | Pre-research | Post-design | Notes |
|---|---|---|---|---|
| G1 | Generated files are read-only: never hand-edit `zz_generated.*` / `generated.pb.go`; run `make update` (AGENTS.md) | PASS | PASS | All deepcopy, conversion, defaults, protobuf, openapi, clients, listers, informers, applyconfigs and declarative validation come from `make update` (R20). |
| G2 | go.mod/go.work generated; no `go mod tidy` (AGENTS.md) | PASS | PASS | No new external dependencies. `pkg/` already depends on `k8s.io/kubectl` (for the sysadmin profile test). |
| G3 | Staging is source of truth; never import `k8s.io/kubernetes` from staging (AGENTS.md) | PASS | PASS | External types, kubectl command and proxy observer/relay live in staging and import only staging. Authorizer, admission, registry and controllers live in `pkg/`/`plugin/`. |
| G4 | Boilerplate header on every `.go` file (AGENTS.md) | PASS | PASS | `hack/verify-boilerplate.sh` runs in `make verify`. |
| G5 | Focused, reviewable changes; relevant (not trivial) tests (AGENTS.md) | PASS | PASS | Delivery is split into reviewable PR slices (below). Tests are mapped to FRs in quickstart §4. |
| G6 | New API off by default, Alpha behind a feature gate (KEP/API conventions) | PASS | PASS | Gate plus runtime-config. The authorizer type is rejected when the gate is off (R19). |
| G7 | Security: no privilege escalation across tenant boundaries (spec trust model) | PASS | PASS | The authorizer never denies and only allows streaming subresources. Node approval is cluster-scoped. Recordings are protected. Credentials are scoped and checked live. All 10 spec deviations are implemented (research "Spec decisions carried forward"). |
| G8 | Actionable error messages (AGENTS.md communication prefs) | PASS | PASS | Error templates are in [contracts/api-access-v1alpha1.md](./contracts/api-access-v1alpha1.md). |

No violations. Complexity Tracking lists only the deliberate design costs that reviewers will ask about.

## Project Structure

### Documentation (this feature)

```text
specs/001-jit-workload-access/
├── plan.md              # This file
├── research.md          # Phase 0: decisions R1–R20
├── data-model.md        # Phase 1: types, validation, state machines
├── quickstart.md        # Phase 1: validation guide
├── contracts/
│   ├── api-access-v1alpha1.md
│   ├── authorization-and-rbac.md
│   ├── grant-credential.md
│   ├── recording-format.md
│   ├── kubectl-access.md
│   └── configuration-and-notifications.md
├── checklists/requirements.md
└── tasks.md             # Phase 2 (/speckit-tasks; not created here)
```

### Source Code (repository root)

```text
# API types (staging is source of truth for external types)
staging/src/k8s.io/api/access/v1alpha1/            # types.go, register.go, doc.go (+ generated)
staging/src/k8s.io/api/roundtrip_test.go           # register group
staging/src/k8s.io/client-go/...                   # generated clientset/informers/listers/applyconfigs (make update)
pkg/apis/access/                                   # internal types, register.go, install/, v1alpha1/ (defaults), validation/
pkg/api/testing/install.go, pkg/controlplane/import_known_versions.go, ... # group install hooks

# kube-apiserver: storage, subresources, session gate
pkg/registry/access/rest/storage_access.go         # RESTStorageProvider (gated)
pkg/registry/access/workloadaccessrequest/         # strategy.go (requester, intersection), storage/ (main, status)
pkg/registry/access/workloadaccessrequest/decision/  # approve/deny/revoke/done REST (create-only)
pkg/registry/access/workloadaccessrequest/token/   # token REST
pkg/registry/access/workloadaccessrequest/sessiongate/  # coverage, CAS reservation, SessionTracker, RecordingSink
pkg/registry/access/workloadaccessrecording/       # strategy + storage
pkg/registry/access/workloadaccesspolicy/          # strategy + storage
pkg/registry/core/pod/rest/subresources.go         # SessionGate hook in Exec/Attach/PortForward Connect
pkg/registry/core/rest/storage_core.go             # inject gate when feature enabled
pkg/controlplane/instance.go, cmd/kube-apiserver/app/aggregator.go,
pkg/kubeapiserver/default_storage_factory_builder.go, hack/lib/init.sh

staging/src/k8s.io/apiserver/pkg/util/proxy/       # StreamObserver option on stream translator; recordingportforward.go (SPDY relay)

# authn / authz / admission
staging/src/k8s.io/apiserver/pkg/apis/apiserver/   # allow AuthorizerType "WorkloadAccess" (validation)
pkg/kubeapiserver/authorizer/modes/modes.go, reload.go, config.go
plugin/pkg/auth/authorizer/workloadaccess/         # authorizer + informer index
pkg/serviceaccount/workloadaccess/                 # grant JWT claims, generator, validator
pkg/kubeapiserver/authenticator/config.go          # wire grant token authenticator; reserved audience check
pkg/kubeapiserver/options/                         # flag/config validation
plugin/pkg/admission/workloadaccess/               # policy, recording immutability, protected deletion
pkg/kubeapiserver/options/plugins.go               # register admission plugin
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/   # roles, aggregation, controller roles, golden testdata

# features
pkg/features/kube_features.go                      # WorkloadAccessRequests (Alpha 1.39)
test/compatibility_lifecycle/reference/            # regenerated feature lists

# kube-controller-manager
cmd/kube-controller-manager/app/access.go          # controller descriptors (gated)
cmd/kube-controller-manager/names/controller_names.go
pkg/controller/workloadaccess/request/             # expiry, retention GC, sev1 escalation, notifier
pkg/controller/workloadaccess/nodedebug/           # debug pod lifecycle
pkg/controller/workloadaccess/config/ (+ v1alpha1) # component config
staging/src/k8s.io/kube-controller-manager/config/v1alpha1/  # external component config fields

# kubectl
staging/src/k8s.io/kubectl/pkg/cmd/access/         # request, list, describe, approve, deny, revoke, done, amend, watch, replay, token, exec
staging/src/k8s.io/kubectl/pkg/cmd/cmd.go          # register behind KUBECTL_ACCESS
staging/src/k8s.io/kubectl/pkg/cmd/util/helpers.go # FeatureGate constant
pkg/printers/internalversion/printers.go           # table columns for the three kinds

# tests
test/integration/workloadaccess/                   # see quickstart §4
test/integration/etcd/data.go                      # storage fixtures
test/e2e/auth/workload_access.go                   # [Feature:WorkloadAccessRequests]
```

**Structure Decision**: The feature uses the existing monorepo layout. The new API group follows the
`lifecycle.k8s.io` precedent (commit `fc558fb4e9f`). The authorizer sits next to `node` and `rbac` in
`plugin/pkg/auth/authorizer`. The admission plugin goes under `plugin/pkg/admission`. Controllers go under
`pkg/controller` and are registered like `evictionrequest`. Stream capture is a generic, opt-in extension
in staging `apiserver/pkg/util/proxy`, so it can't import `k8s.io/kubernetes`. The kubectl command is in
staging `kubectl/pkg/cmd`.

### Delivery slices (reviewable PRs, in dependency order)

1. Feature gate, API types, validation, registry (main and status), printers, generated code, etcd and
   round-trip fixtures. (US1/US2 data only)
2. Decision subresources, requester-only strategy, generation-bound approval, admission plugin (policy,
   protection), RBAC bootstrap. (US1, US2, US4 control plane)
3. Authorizer, session gate with CAS reservation, SessionTracker, stream observer, port-forward relay,
   recording sink. (US1, US3, US5)
4. kube-controller-manager request controller (expiry, retention, escalation, notifier). (US8, FR-038)
5. Grant credential issue, authenticator and scoping. (US7)
6. Node targets: approval permission, node-debug controller. (US6)
7. `kubectl access`. Integration and e2e suites complete with each slice. Docs and KEP updates.

## Complexity Tracking

> No constitution violations. Deliberate design costs, recorded for reviewers:

| Design cost | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| JIT sessions always terminated at the apiserver (no direct-to-kubelet proxy, legacy SPDY refused) | Recording needs demultiplexed streams in-process (FR-032) | Raw passthrough can't be attributed per stream, and node-side recording is out of scope (N2) |
| Port-forward SPDY-terminating relay | Per-connection port, open/close and byte counts | The existing tunnel is opaque to SPDY framing |
| CAS reservation in request status (256-session cap) | Exact session limit across apiservers (FR-023) | A cached count or a second object can't be made atomic with the existing storage interface |
| Separate token authenticator with a reserved audience | Credentials limited to one purpose and checked live (FR-040–FR-042) | Reusing SA tokens or user impersonation carries the requester's full identity |
| Fixed `workload-access-system` namespace | Bootstrap RBAC and the authorizer must agree. Keeps root pods out of tenant namespaces (FR-030) | A configurable namespace needs cross-component config plumbing. Deferred to Beta |
