# Implementation Plan: Just-in-Time Workload Access

**Branch**: `001-jit-workload-access` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/001-jit-workload-access/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a built-in request/approve workflow: an engineer gets time-bound `exec`/`attach`/`port-forward` access to workloads in namespaces labelled `workloadaccess.k8s.io/mode=jit`. Every session is recorded, and node debugging is available under cluster-level approval. It ships as Alpha behind feature gate `WorkloadAccessRequests` (off by default) and the `workloadaccess.k8s.io/v1alpha1` API.

Technical approach (details and alternatives in [research.md](./research.md)):

- **API**: new group with `WorkloadAccessRequest` (subresources `status`, `approval`, `revocation`, `credential`), `WorkloadAccessPolicy` (singleton per namespace) and write-once `WorkloadAccessRecording` chunks.
- **Access decision**:
  - A trailing `WorkloadAccess` authorizer that can only `Allow` or abstain, so it never denies what existing authorization allows.
  - An authoritative **session gate** in the pod `exec`/`attach`/`portforward` `Connect` handlers. It does a quorum read, checks scope, and claims a session number with an etcd compare-and-swap on `status` before the stream exists.
- **Recording**: in kube-apiserver. JIT sessions are forced through the WebSocket→SPDY stream translator (exec/attach) and the tunneling handler with a passive SPDY frame observer (port-forward). Output goes to gzip'd asciicast v2 chunks in etcd. Recording fails closed.
- **Revocation and expiry**: a per-apiserver `SessionTracker` with expiry timers, watch-triggered re-checks and a 10 s authoritative poll. Sessions close within 30 s and fail closed.
- **Approval**: intersection of proposed and approved scope. Narrowing is immediate; expansion waits for re-approval. Approval is pinned to a generation. Self-approval checks compare username and UID. Node targets need cluster-scoped `approve` on `nodetargets`.
- **Terminal services**: opaque `k8swac.` bearer tokens hashed in status. They authenticate to a credential-only identity that a first-in-chain guard confines to session operations, and are always checked against live request state.
- **Controller** (`workloadaccess` in kube-controller-manager): expiry, events, sev1 escalation (never auto-approve), best-effort notification webhook, node-debug pods in the isolated privileged namespace `kube-workload-access`, and recording retention.
- **kubectl**: `kubectl access …` behind `KUBECTL_WORKLOAD_ACCESS=true`. Plain `kubectl exec` needs no new flags.

## Technical Context

**Language/Version**: Go 1.27 (per `go.mod`; toolchain go1.27.4), Kubernetes v1.39 development cycle

**Primary Dependencies**: In-tree only. `k8s.io/apiserver` (generic registry, authorizer/authenticator interfaces, `util/proxy` stream translator and tunneling handler, audit), `k8s.io/apimachinery`, `k8s.io/client-go` (generated typed clients, informers, listers, applyconfigurations), `k8s.io/component-base` (feature gates, metrics), `k8s.io/kubectl`, `github.com/moby/spdystream` (already vendored; frame parsing), Go stdlib `compress/gzip`, `crypto/rand`, `crypto/sha256`, `crypto/subtle`. No new vendored dependencies.

**Storage**: etcd through the generic registry (`workloadaccessrequests`, `workloadaccesspolicies`, `workloadaccessrecordings`). Recordings are chunked at ≤ 1 MiB per object, capped at 64 MiB per session, with 720h default retention after the request ends.

**Testing**: `go test` through `make test` (unit), `make test-integration WHAT=./test/integration/workloadaccess` (apiserver + etcd + fake kubelet streaming server), e2e in `test/e2e/auth/workload_access.go` with `framework.WithFeatureGate(features.WorkloadAccessRequests)`, and `make verify`.

**Target Platform**: Linux control plane (kube-apiserver, kube-controller-manager), kubectl on Linux/macOS/Windows. Node debug environments run on Linux nodes. On Windows nodes they use the `HostProcess` variant that mirrors kubectl's sysadmin profile.

**Project Type**: Distributed system or platform. Built-in API, authorizer, authenticator, admission plugin, controller and CLI inside the Kubernetes monorepo.

**Performance Goals**: Session admission adds ≤ 1 s p99 (SC-002). System processing from filing to usable is ≤ 5 s excluding human time (SC-001). Revocation, expiry and narrowing propagate in ≤ 30 s (SC-005). With a limit of N, 50 concurrent session attempts never admit more than N (SC-006).

**Constraints**:

- Never deny what existing authorization allows (FR-003).
- Fail closed when state can't be verified (FR-026) and when a session can't be recorded (FR-032).
- No node-side component (spec assumption, PRD N2).
- Zero behaviour change with the gate off or in non-JIT namespaces (SC-010).
- Generated files only through `make update`.
- No `k8s.io/kubernetes` imports from staging.
- No new dependencies.

**Scale/Scope**: Requests are human-filed, so tens per namespace per day; sessions per request are usually under 10. Memory cost in kube-apiserver is two small informers (namespaces are already cached; requests are new) plus about 1 MiB of buffer per open JIT session. No pod informer is added to the apiserver. 8 user stories, 53 FRs. Roughly 12 new packages plus generated code.

No `NEEDS CLARIFICATION` items remain. Every unknown is resolved in [research.md](./research.md) R1–R20.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (research R20). The binding rules are the repository's `AGENTS.md` plus Kubernetes API/KEP policy:

| # | Gate | Pre-research | Post-design |
|---|------|--------------|-------------|
| G1 | **Generated files are read-only.** `zz_generated.*`, `generated.pb.go`, openapi, applyconfigurations, client-go clientsets, informers and listers, and API testdata come from `make update` only. | PASS (planned) | PASS. The source tree below separates hand-written from generated files. Tasks must run `make update`. |
| G2 | **go.mod/go.work untouched; no `go mod tidy`.** | PASS | PASS. No new dependencies (spdystream, gzip and sha256 are already available). |
| G3 | **Staging is the source of truth; no `k8s.io/kubernetes` imports from staging.** | PASS | PASS. Versioned types are in `staging/src/k8s.io/api/workloadaccess`. Stream hooks in `staging/src/k8s.io/apiserver/pkg/util/proxy` are interfaces only. kubectl uses client-go only. The node-debug pod builder is duplicated in `pkg/` instead of imported from kubectl. |
| G4 | **Boilerplate header on every `.go` file.** | PASS (planned) | PASS. `hack/verify-boilerplate.sh` is part of `make verify`. |
| G5 | **Focused, reviewable changes; relevant tests, no trivial ones.** | PASS | PASS. Work is split into per-story PR-sized slices (API, then authz and session gate, recording, controller, credential, node, kubectl). Tests target security invariants and acceptance scenarios. |
| G6 | **Feature gate and API lifecycle.** New behaviour sits behind an Alpha gate that is off by default, and the API group is disabled by default in runtime-config. | PASS | PASS. `WorkloadAccessRequests` is alpha in 1.39 in `pkg/features/kube_features.go` (versioned spec). Bootstrap RBAC, authorizer, authenticator, admission plugin, controller, system namespace and kubectl command are all gated. |
| G7 | **API conventions.** spec/status split, subresources for distinct permissions, system-set identity fields, enum validation with field paths. | PASS | PASS. Recordings have no spec/status because they're immutable. This is documented in data-model §3 and follows the `Event` and `ControllerRevision` precedent. |
| G8 | **Error messages are actionable and specific** (AGENTS.md). | PASS | PASS. Every refusal and validation message is fixed in [contracts/api-types.md](./contracts/api-types.md) and [contracts/authorization.md §3](./contracts/authorization.md), and is tested verbatim. |
| G9 | **Security: no new privilege paths** (spec SC-009). | PASS | PASS. The guard denies credential identities everything else. No bootstrap role writes status or recordings. Node approval needs cluster scope. The node-debug namespace has no tenant bindings. Workload coverage relies on admission-stamped controller UIDs. |

No violations, so Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-jit-workload-access/
├── plan.md              # This file
├── research.md          # Phase 0: decisions R1–R20
├── data-model.md        # Phase 1: entities, fields, validation, state machine
├── quickstart.md        # Phase 1: validation scenarios
├── contracts/
│   ├── api-types.md            # REST surface, subresource bodies, error contract
│   ├── authorization.md        # authorizer chain, session gate, refusal messages, credential token, RBAC
│   ├── kubectl-cli.md          # kubectl access command contract
│   ├── recording-format.md     # asciicast v2 / port-forward NDJSON chunk format
│   └── notification-webhook.md # Events and notification payload
├── checklists/requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 (/speckit-tasks; not created here)
```

### Source Code (repository root)

Hand-written files are listed. Generated files appear as `(gen)` and come only from `make update`.

```text
pkg/features/kube_features.go                         # + WorkloadAccessRequests (alpha 1.39, default false)
staging/src/k8s.io/kubectl/pkg/cmd/util/helpers.go    # + KUBECTL_WORKLOAD_ACCESS FeatureGate

# --- API ---
staging/src/k8s.io/api/workloadaccess/v1alpha1/
├── doc.go, register.go, types.go                     # versioned types, +k8s tags, prerelease-lifecycle 1.39
└── (gen) generated.pb.go, generated.proto, zz_generated.*, types_swagger_doc_generated.go
pkg/apis/workloadaccess/
├── doc.go, register.go, types.go                     # internal types
├── install/install.go
├── fuzzer/fuzzer.go
├── v1alpha1/{doc.go, register.go, defaults.go}       # duration=1h default, allowNodeTargets=true
├── validation/validation.go (+_test)                 # data-model rules, scope intersection helpers
└── (gen) zz_generated.*
pkg/registry/workloadaccess/
├── rest/storage_workloadaccess.go                    # RESTStorageProvider (needs Authorizer, loopback client)
├── workloadaccessrequest/
│   ├── strategy.go (+_test)                          # requester stamping, requester-only edits, narrowing propagation, status rules
│   ├── approval.go (+_test)                          # approval REST: self-approval, nodetargets authz, generation pin, caps
│   ├── revocation.go (+_test)
│   ├── credential.go (+_test)                        # token mint, hash, cap 16
│   └── storage/storage.go (+_test)
├── workloadaccesspolicy/{strategy.go, storage/storage.go} (+_test)
└── workloadaccessrecording/{strategy.go, storage/storage.go} (+_test)   # create-only by system:apiserver, immutable
pkg/controlplane/instance.go                          # + provider registration
pkg/controlplane/apiserver/options/options.go         # + kube-workload-access system namespace when gated
pkg/api/testing/, test/integration/etcd/data.go, hack/lib/init.sh,
pkg/controlplane/import_known_versions.go, pkg/printers/internalversion/printers.go (+_test)
api/openapi-spec/, api/discovery/, staging/.../api/testdata/  (gen)
staging/src/k8s.io/client-go/{kubernetes,informers,listers,applyconfigurations}/... (gen)

# --- Shared runtime library (kube-apiserver side) ---
pkg/workloadaccess/
├── coverage/coverage.go (+_test)                     # Usable, EffectiveScope, Covers (controller-uid chain, node envs)
├── session/
│   ├── gate.go (+_test)                              # standing check (WithoutJIT), quorum read, CAS claim, audit annotations
│   ├── tracker.go (+_test)                           # timers, watch re-check, 10s authoritative poll, fail-closed
│   └── metrics.go
├── recording/
│   ├── recorder.go (+_test)                          # chunking, flush, size cap, fail-closed
│   ├── asciicast.go (+_test)                         # exec/attach encoder
│   └── portforward.go (+_test)                       # SPDY frame observer → NDJSON events
└── context.go                                        # WithoutJIT marker
pkg/registry/core/pod/rest/subresources.go (+_test)   # Exec/Attach/PortForward REST call gate; force translator/tunnel for JIT
pkg/registry/core/pod/storage/storage.go, pkg/registry/core/rest/storage_core.go  # inject gate

# --- Staging hooks (interfaces only) ---
staging/src/k8s.io/apiserver/pkg/util/proxy/
├── streamtranslator.go (+_test)                      # Options.Observer (StreamObserver), Options.Context cancel
└── streamtunnel.go (+_test)                          # optional byte-stream tap + cancel for tunneling handler

# --- Authn / Authz / Admission ---
plugin/pkg/auth/authorizer/workloadaccess/
├── authorizer.go (+_test)                            # trailing Allow-or-NoOpinion authorizer
└── guard.go (+_test)                                 # first-in-chain credential guard
pkg/kubeapiserver/authorizer/config.go                # wire guard first / authorizer last when gated
plugin/pkg/auth/authenticator/token/workloadaccess/authenticator.go (+_test)
pkg/kubeapiserver/authenticator/config.go             # wire token authenticator when gated
plugin/pkg/admission/workloadaccess/admission.go (+_test)   # controller-uid stamping, policy enforcement
pkg/kubeapiserver/options/plugins.go                  # register + default-on (no-op unless gated)
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/{policy.go, controller_policy.go, namespace_policy.go} (+testdata regen)

# --- Controller ---
pkg/controller/workloadaccess/
├── controller.go (+_test)                            # lifecycle: expiry, pending TTL, endTime
├── events.go (+_test)                                # history → Events, escalation
├── notifier.go (+_test)                              # webhook queue, retries, metrics
├── nodedebug.go (+_test)                             # sysadmin-equivalent pod, PSA label, orphan sweep
├── retention.go (+_test)
└── metrics.go
cmd/kube-controller-manager/app/workloadaccess.go     # descriptor, gated
cmd/kube-controller-manager/names/controller_names.go
pkg/controller/workloadaccess/config/ + cmd/kube-controller-manager/app/options/workloadaccesscontroller.go
                                                      # --workload-access-node-debug-image, -recording-retention, -notification-kubeconfig
# (component config types under pkg/controller/workloadaccess/config are internal; (gen) deepcopy)

# --- kubectl ---
staging/src/k8s.io/kubectl/pkg/cmd/access/
├── access.go, request.go, list.go, describe.go, decide.go (approve/deny), revoke.go (revoke/done),
├── edit.go, credential.go, replay.go, watch.go, diff.go   (each +_test)
staging/src/k8s.io/kubectl/pkg/cmd/cmd.go             # register when KUBECTL_WORKLOAD_ACCESS=true

# --- Tests ---
test/integration/workloadaccess/
├── main_test.go, fakekubelet.go
├── lifecycle_test.go, approval_test.go, expansion_test.go
├── session_test.go (incl. TestSessionLimitConcurrent, 50-way), revocation_test.go (30s bound)
├── recording_test.go, credential_test.go, policy_test.go, nodetarget_test.go
└── privilege_test.go                                 # SC-009 negative suite
test/e2e/auth/workload_access.go
```

**Structure Decision**: Follow the monorepo's existing layout for a new built-in API group and its consumers:

| Part | Location |
|------|----------|
| Types | `pkg/apis` and `staging/src/k8s.io/api` |
| Storage | `pkg/registry/<group>` |
| Authorizer and authenticator | `plugin/pkg/auth/{authorizer,authenticator}` (like `node` and `bootstrap`) |
| Admission | `plugin/pkg/admission` |
| Controller | `pkg/controller` + `cmd/kube-controller-manager/app` |
| kubectl | `staging/src/k8s.io/kubectl/pkg/cmd` |

Session and recording logic shared by the pod `Connect` handlers, the authorizer and the tracker goes in a new `pkg/workloadaccess/` library. That keeps `pkg/registry/core/pod/rest` changes to a few lines of injection.

## Delivery slices (input for `/speckit-tasks`)

| Slice | Stories | Content | Exit criterion |
|-------|---------|---------|----------------|
| S0 Foundation | — | Gate, API types, `make update`, registry with strategies/validation, RBAC, printers, etcd storage test data | `make verify`, API round-trip and validation tests pass |
| S1 Core loop | US1, US2 | Approval/revocation REST, authorizer, session gate (standing check, CAS claim), tracker, `kubectl access request/list/describe/approve/deny/revoke/done` | Quickstart scenario 1 in integration |
| S2 Recording | US3 | Staging stream hooks, recorder, asciicast and port-forward observer, recording strategy, retention loop, `replay` | Quickstart scenario 2; zero unrecorded sessions |
| S3 Policy and limits | US4 | Policy API, admission enforcement, `maxSessions` path, 50-way concurrency test | Scenario 3 |
| S4 Expansion | US5 | Intersection scope, history/diff, generation-pinned re-approval, `access edit` | Scenario 4 |
| S5 Credentials | US6 | Credential subresource, token authenticator, guard | Scenario 5 |
| S6 Node targets | US7 | System namespace, controller node-debug loop, `nodetargets` approval check | Scenario 6 |
| S7 Events and notifications | US8 | Event emission, escalation, notifier, `access watch`, metrics | Scenario 7; metrics present |
| S8 Hardening | all | SC-009 privilege suite, e2e, gate-off/non-JIT regression (SC-010), migration-guide notes for the KEP | Full integration and e2e green |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. The design choices that add moving parts are justified by spec requirements rather than constitution exceptions and are recorded in research.md:

| Choice | Why needed | Simpler alternative rejected because |
|--------|------------|--------------------------------------|
| Session gate in `Connect` in addition to an authorizer | FR-024 and FR-026 need authoritative, atomic admission | An authorizer alone reads caches and can't count sessions (R2) |
| Admission-stamped `controller-uid` | FR-023: owner refs are forgeable by pod creators | Owner-ref matching alone (R9) |
| Separate credential guard authorizer | FR-040: credential must never pick up other permissions, even through accidental bindings | Relying on "no RBAC binds that group" (R10) |
| Dedicated `kube-workload-access` namespace | FR-029: isolate the privileged pod from tenants without a PSA exemption | Tenant namespace plus exemption (R13) |
