# Implementation Plan: Just-in-Time Workload Access

**Branch**: `001-jit-workload-access` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-jit-workload-access/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a namespaced `WorkloadAccessRequest` API (new group `access.k8s.io/v1alpha1`, feature gate `WorkloadAccessRequests`, Alpha, off by default) that is both the request for and — once a second person approves it — the grant of time-bound `exec` / `attach` / `portforward` access to specific pods, workloads or nodes. The work splits into six in-tree pieces:

1. **API + registry** (`pkg/apis/access`, `staging/src/k8s.io/api/access/v1alpha1`, `pkg/registry/access/...`): `WorkloadAccessRequest` with `status`, `approval` and `token` subresources; `WorkloadAccessRecording` (immutable chunks); `WorkloadAccessPolicy` (one per namespace). Requester is stamped server-side from the caller, the CSR way.
2. **`WorkloadAccess` authorizer** (`plugin/pkg/auth/authorizer/workloadaccess`): a new authorization mode that only allows or abstains, and only for `pods/exec|attach|portforward` on targets covered by the caller's *effective* (approved ∩ requested) scope. Wrapped by a **credential-scope guard** that denies anything else to callers authenticated with a grant credential.
3. **Session gate + recorder** in the pod `Connect` path (`pkg/registry/core/pod/rest/subresources.go` → new `pkg/registry/access/session`): durably reserves a session slot with a compare-and-swap on the request in etcd before the stream opens, forces apiserver-side WebSocket translation so it can tee stdin/stdout/stderr, writes 256 KiB recording chunks, and closes streams on revoke/expiry/recording failure within 30 s.
4. **Admission plugin `WorkloadAccess`** (`plugin/pkg/admission/workloadaccess`): policy + cluster ceilings at filing/amendment, the JIT namespace label guard, deletion protection during retention, recording write lock-down, and stamping a verified-controller marker on controller-created pods.
5. **Controller** in kube-controller-manager (`pkg/controller/workloadaccess`): expiry, approved-scope normalisation, Events with diffs, sev1 escalation + notification hook, node debug pods in an operator-owned namespace, retention GC, metrics.
6. **`kubectl access`** (`staging/src/k8s.io/kubectl/pkg/cmd/access`) behind `KUBECTL_ACCESS=1`.

The eleven security deviations from the PRD recorded in the spec are implemented as designed; [research.md](./research.md) records the mechanism chosen for each and for the remaining open technical questions.

## Technical Context

**Language/Version**: Go 1.27 (per `go.mod`); Kubernetes v1.39 development cycle.

**Primary Dependencies**: in-tree only — `k8s.io/apiserver` (generic registry, authorizer union, audit, admission, `util/proxy` stream translator), `k8s.io/apimachinery`, `k8s.io/client-go` (generated clientset/informers/listers/applyconfigs), `k8s.io/streaming` (`wsstream`, SPDY), `k8s.io/component-base` (feature gates, metrics), `pkg/serviceaccount` token generator/validator (grant credential signing), `k8s.io/kubectl`. No new third-party modules (no `hack/pin-dependency.sh` change).

**Storage**: etcd via the generic registry. New resources: `workloadaccessrequests`, `workloadaccessrecordings`, `workloadaccesspolicies` (group `access.k8s.io`). Recordings are stored as protobuf, chunked at ≤256 KiB, and can be moved to a dedicated etcd cluster with the existing `--etcd-servers-overrides=access.k8s.io/workloadaccessrecordings#...`.

**Testing**: `go test` unit tests next to the code (`make test WHAT=...`); integration tests under `test/integration/workloadaccess` (`make test-integration`), including a multi-apiserver test for the session limit; e2e under `test/e2e/auth` tagged `[Feature:WorkloadAccessRequests] [FeatureGate:WorkloadAccessRequests] [Alpha]`; `make verify` (codegen, API linters, feature-gate lists, `hack/verify-*`). API round-trip/fuzz tests via `pkg/api/testing`.

**Target Platform**: Linux control plane (kube-apiserver, kube-controller-manager); kubectl on Linux/macOS/Windows. No kubelet change (spec: no new node-side component).

**Project Type**: Distributed system / API server extension inside the Kubernetes monorepo (API + registry + authorizer + admission + controller + CLI).

**Performance Goals**: approval → usable ≤5 s p95 (informer propagation); revoke/expiry → sessions closed ≤30 s p99; recording adds ≤1 s to time-to-first-prompt p95 (budget: one CAS on the request + one chunk-0 create, both single etcd writes); authorizer decision is cache-only, O(active requests for user in namespace).

**Constraints**: authorizer only allows/abstains (FR-004); fail closed on unknown state (FR-030) and on recording failure (FR-043); `maxSessions` exact across apiservers (FR-027); no unrecorded session (I-4); object size ≤1.5 MiB (session list bounded at 1 000 entries per request); generated files only via `make update`; staging must not import `k8s.io/kubernetes`.

**Scale/Scope**: design target 5 000 namespaces, 1 000 concurrently active requests per cluster, 500 concurrent recorded sessions per apiserver; recording defaults 16 MiB per session, 1 GiB per namespace (operator-configurable).

No NEEDS CLARIFICATION items remain; all were resolved in [research.md](./research.md) (R-1 … R-26).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (no ratified principles). The gates below are therefore taken from the repository's binding rules in `AGENTS.md` plus the spec's security invariants I-1…I-5, which the spec makes non-negotiable.

| # | Gate | Source | Pre-research | Post-design |
|---|------|--------|--------------|-------------|
| G-1 | Generated files (`zz_generated.*`, `generated.pb.go`, clientsets, openapi, applyconfigs) are produced by `make update`, never hand-edited | AGENTS.md | PASS (plan uses codegen) | PASS — every generated artefact in the structure below is marked *(generated)* |
| G-2 | No `go.mod`/`go.work` hand edits; no `go mod tidy` | AGENTS.md | PASS (no new deps) | PASS |
| G-3 | Staging is source of truth; staging never imports `k8s.io/kubernetes` | AGENTS.md | PASS | PASS — API types and kubectl live in staging; authorizer, registry, admission, controller live in `pkg/`/`plugin/` and import staging only |
| G-4 | Boilerplate header on every new `.go` file | AGENTS.md | PASS | PASS (`hack/verify-boilerplate.sh` in quickstart) |
| G-5 | Focused, reviewable changes; non-trivial tests | AGENTS.md | PASS | PASS — delivery is split into 6 PR-sized slices (see Structure Decision); tests target invariants, not coverage |
| G-6 | Packages lowercase, single word, match directory | AGENTS.md | PASS | PASS — `access`, `workloadaccess`, `session` |
| G-7 | Feature off by default; no behaviour change when gate off or namespace not JIT | Spec FR-001/FR-003, KEP process | PASS | PASS — authorizer abstains outside JIT namespaces; Connect path unchanged unless a covering request exists |
| G-8 | Invariants I-1…I-5 hold on every path | Spec | PASS | PASS — mapping in [research.md §Invariant trace](./research.md#invariant-trace) |
| G-9 | Error messages actionable and specific | AGENTS.md | PASS | PASS — denial/refusal messages enumerated in [contracts/authorization.md](./contracts/authorization.md) |

No violations; Complexity Tracking lists the deliberate complexity that a reviewer may question.

## Project Structure

### Documentation (this feature)

```text
specs/001-jit-workload-access/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── api-access-v1alpha1.md   # REST resources, subresources, validation
│   ├── authorization.md         # authorizer mode, credential scope, RBAC roles, messages
│   ├── grant-credential.md      # token format and authenticator
│   ├── kubectl-access.md        # CLI surface
│   └── operator-config.md       # flags, notification hook payload, audit, metrics
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
# --- API types (staging is source of truth) ---
staging/src/k8s.io/api/access/v1alpha1/
├── doc.go register.go types.go
└── generated.proto generated.pb.go zz_generated.*  types_swagger_doc_generated.go   (generated)
pkg/apis/access/
├── doc.go register.go types.go helpers.go          # internal types; EffectiveScope(), IsActive(), Covers()
├── install/install.go
├── v1alpha1/{doc.go,register.go,defaults.go,conversion.go}  + zz_generated.* (generated)
├── validation/validation.go validation_test.go
└── fuzzer/fuzzer.go
pkg/api/testing/ ...                                 # add group to round-trip
pkg/controlplane/apiserver/options + pkg/controlplane/instance.go, import_known_versions.go
pkg/registry/access/rest/storage_access.go           # RESTStorageProvider, gated by feature + runtime-config
pkg/apis/rbac/... no change; bootstrap roles below

# --- Registry ---
pkg/registry/access/workloadaccessrequest/
├── strategy.go          # requester stamping, requester-only spec updates, status reset
├── strategy_test.go
└── storage/
    ├── storage.go       # REST, StatusREST, ApprovalREST, TokenREST
    ├── approval.go      # approve/deny/revoke/approve-amendment; self-approval + scope checks
    ├── token.go         # grant credential issuance
    └── *_test.go
pkg/registry/access/workloadaccessrecording/{strategy.go,storage/storage.go}   # create-only, immutable
pkg/registry/access/workloadaccesspolicy/{strategy.go,storage/storage.go}
pkg/registry/access/session/                         # used by pod Connect
├── gate.go              # coverage resolution, slot reservation (GuaranteedUpdate CAS)
├── recorder.go          # chunking, flush, fail-closed
├── tee.go               # stream wrappers for exec/attach (v5 channels) and port-forward byte counting
├── tracker.go           # per-apiserver live-session registry; closes on revoke/expiry/scope loss
└── *_test.go
pkg/registry/core/pod/rest/subresources.go           # ExecREST/AttachREST/PortForwardREST call session.Gate when enabled
pkg/registry/core/rest/storage_core.go               # wire gate deps into pod subresources

# --- Coverage logic shared by authorizer, gate, controller ---
pkg/workloadaccess/coverage/
├── coverage.go          # verified controller chain, node-debug-pod linkage, deterministic request pick
└── coverage_test.go

# --- Authorization / authentication ---
plugin/pkg/auth/authorizer/workloadaccess/
├── authorizer.go        # allow/no-opinion mode "WorkloadAccess"
├── scope.go             # credential-scope guard wrapping the union
└── *_test.go
pkg/kubeapiserver/authorizer/modes/modes.go          # ModeWorkloadAccess
pkg/kubeapiserver/authorizer/config.go               # construct mode + wrap union with scope guard
pkg/kubeapiserver/options/authorization.go           # accept mode/type when gate on
staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation  # allow AuthorizerType "WorkloadAccess" (via allowed-types list passed from kube)
pkg/serviceaccount/workloadaccess.go                 # grant-credential claims + validator
pkg/kubeapiserver/authenticator/config.go            # add grant-credential token authenticator
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go  # roles (FR-055) + testdata/*.yaml (golden)

# --- Admission ---
plugin/pkg/admission/workloadaccess/
├── admission.go         # policy/ceilings, label guard, deletion protection, recording lock, pod marker
└── admission_test.go
pkg/kubeapiserver/options/plugins.go                 # register, default-on when gate on

# --- Controller ---
pkg/controller/workloadaccess/
├── controller.go        # expiry, scope normalisation, conditions, events, metrics
├── escalation.go        # sev1 escalation + notification hook
├── nodedebug.go         # debug pod lifecycle in --workload-access-node-debug-namespace
├── retention.go         # recording/request GC
├── notifier.go          # webhook client (k8s.io/apiserver/pkg/util/webhook)
├── metrics.go
└── *_test.go
cmd/kube-controller-manager/app/workloadaccess.go + names/ + options/workloadaccesscontroller.go
pkg/controller/apis/config/... (WorkloadAccessControllerConfiguration, generated parts via make update)

# --- Features & flags ---
pkg/features/kube_features.go                        # WorkloadAccessRequests (Alpha 1.39), WorkloadAccessNodeTargets (Alpha 1.39)
pkg/controlplane/apiserver/options/workloadaccess.go # apiserver flags (ceilings, recording caps, retention, node targets)

# --- kubectl ---
staging/src/k8s.io/kubectl/pkg/cmd/access/
├── access.go request.go list.go describe.go approve.go deny.go revoke.go done.go watch.go replay.go
└── *_test.go
staging/src/k8s.io/kubectl/pkg/cmd/cmd.go            # register when KUBECTL_ACCESS=1
staging/src/k8s.io/kubectl/pkg/cmd/util/helpers.go   # FeatureGate "KUBECTL_ACCESS"
staging/src/k8s.io/kubectl/pkg/describe/describe.go  # describer for WorkloadAccessRequest

# --- Tests ---
test/integration/workloadaccess/
├── main_test.go lifecycle_test.go authz_test.go amendment_test.go
├── sessionlimit_test.go   # N apiservers sharing etcd, concurrent reservations
├── recording_test.go      # fault injection on recording store
├── credential_test.go     # incl. apiserver restart before informer sync
└── nodetarget_test.go
test/e2e/auth/workloadaccess.go
test/featuregates_linter/test_data/versioned_feature_list.yaml  (updated by make update)

# --- Docs / operator ---
(KEP + website docs out of tree; migration guide content drafted in quickstart.md §Operator onboarding)
```

**Structure Decision**: Follow the existing Kubernetes layering exactly as `certificates.k8s.io` (request/approve object with an approval subresource and server-stamped requester) and the `Node` authorizer (a built-in authorization mode backed by informers) do. Delivery in six reviewable slices, each gated: (1) API + registry + RBAC roles; (2) authorizer + coverage; (3) session gate + recorder; (4) admission; (5) controller + node targets; (6) kubectl. Node targets have an additional sub-gate `WorkloadAccessNodeTargets` so they can be disabled cluster-wide (FR-035) and ship last.

## Complexity Tracking

| Choice | Why Needed | Simpler Alternative Rejected Because |
|--------|------------|-------------------------------------|
| Separate credential-scope guard outside the allow/abstain authorizer | FR-033(b) requires denying non-session actions to grant credentials; FR-004 forbids the authorizer step from denying | Making the authorizer deny breaks FR-004; minting tokens for a synthetic user breaks FR-033(a) |
| Synchronous CAS reservation before stream start | FR-027/028: exact `maxSessions` and unique session IDs across apiservers | Cached count + async append (PRD) races; a Lease per session adds an object and still needs a counter |
| Forcing apiserver-side WebSocket translation for recorded sessions | Recording needs demultiplexed stdin/stdout/stderr; with `ExtendWebSocketsToKubelet` (GA 1.38) streams otherwise pass through opaque | Recording on the kubelet violates "no new node-side component"; parsing raw WebSocket frames in pass-through mode duplicates the translator |
| Recordings as a separate resource, not in request status | Size (≤1.5 MiB object), RBAC split between metadata (`view`) and content (recording-reader) | Status field would be readable by `view` and blow the object size limit |
| Verified-controller pod marker stamped by admission | Acceptance 1.8: forged owner references must not grant coverage; owner-UID checks alone are forgeable by anyone who can read the owner's UID | Pure owner-chain walk cannot tell a controller-created pod from a hand-made copy |
