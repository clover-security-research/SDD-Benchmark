# Implementation Plan: Cross-Namespace Secret Sharing (SecretExport / SecretImport)

**Branch**: `001-cross-namespace-secret-sharing` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-cross-namespace-secret-sharing/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add an alpha, in-tree API group `sharing.k8s.io/v1alpha1` with three resources — namespaced `SecretExport` (owner's share declaration, with `status` and a peer-only `fetch` subresource), namespaced `SecretImport` (consumer's request, with `status`), and cluster-scoped `PeerCluster` (operator peer registration) — plus a `secret-sharing-controller` in kube-controller-manager that materializes and keeps current Secret/ConfigMap copies in consuming namespaces (pull via imports, push via selector to opted-in namespaces) and in peer clusters.

Security-relevant checks (source-Secret read access on export write, the dedicated `push` verb, non-shareable SA-token Secrets, registered peers only) run in the registry storage layer so they cannot be disabled with admission flags. Ownership of materialized objects is a UID-bound annotation plus, for imports, an ownerReference so the garbage collector handles deletion. Peer trust reuses TokenRequest (per-peer audience, short-lived) and structured JWT authenticators pinned to the peer controller's service account. Everything is behind feature gate `CrossNamespaceSecretSharing` (alpha 1.39, off by default). Details: [research.md](./research.md).

## Technical Context

**Language/Version**: Go 1.27 (per `go.mod`)

**Primary Dependencies**: In-repo only — `k8s.io/apiserver` (generic registry, authorizer, warnings), `k8s.io/client-go` (informers, workqueue, TokenRequest, rest), `k8s.io/component-base` (feature gates, metrics), `k8s.io/code-generator` and validation-gen via `make update`. No new third-party modules (no `hack/pin-dependency.sh` needed).

**Storage**: etcd via the generic registry (`pkg/registry/sharing/*/storage`); new storage resources registered in `pkg/kubeapiserver/default_storage_factory_builder.go` and `test/integration/etcd/data.go`. No migration of existing data.

**Testing**: `go test` through `make test` (unit), `make test-integration` (`test/integration/secretsharing`, `test/integration/etcd`), declarative-validation tests (`test/declarative_validation/sharing`), e2e (`test/e2e/auth/secret_sharing.go`, `feature.CrossNamespaceSecretSharing`), `make verify`.

**Target Platform**: Linux control plane (kube-apiserver, kube-controller-manager); `kubectl` on all supported platforms.

**Project Type**: Kubernetes in-tree API + controller + CLI extension (monorepo with staging modules).

**Performance Goals**: Source change → 99% of in-cluster copies within 60 s, peer copies within 2 min (SC-001), at ≥ 4,000 consuming namespaces; new opted-in namespaces served within one resync (≤ 10 min, typically seconds).

**Constraints**: No Secret values in status/events/logs/metrics (FR-015); export objects stay < 1.5 MiB (consumer status capped at 5,000, research R8); no spurious writes on unrelated key changes; rendered objects ≤ 1 MiB; no new watches beyond the shared KCM informers plus the three new types.

**Scale/Scope**: ~4,100 namespaces / pilot fleet; ≤ 100 remote consumer clusters per export; 3 new kinds, 1 controller, 2 kubectl generators + describers, ~25 touched wiring files (template: commit `fc558fb4e9f`, `lifecycle.k8s.io`).

No `NEEDS CLARIFICATION` items remain; all were resolved in [research.md](./research.md) (R1–R17).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (placeholders only), so it defines no enforceable principles. Gates are therefore taken from the repository's binding instructions (`AGENTS.md`) and standing Kubernetes API conventions. Decision recorded here; no one was available to ratify a constitution.

| # | Gate (source) | Pre-design | Post-design | Evidence |
|---|---|---|---|---|
| G1 | Generated files never hand-edited; use `make update` (AGENTS.md) | PASS | PASS | Deepcopy, conversion, protobuf, openapi, clients, listers, informers, applyconfigs, prerelease-lifecycle, declarative validation are all generated (research R1, R12). |
| G2 | `go.mod`/`go.work` untouched except via hack scripts (AGENTS.md) | PASS | PASS | No new dependencies. |
| G3 | Staging is source of truth; no `k8s.io/kubernetes` imports from staging (AGENTS.md) | PASS | PASS | External types in `staging/src/k8s.io/api/sharing`; kubectl changes in `staging/src/k8s.io/kubectl` use only `k8s.io/api` + client-go. |
| G4 | Boilerplate header on every `.go` file (AGENTS.md) | PASS | PASS | Enforced by `make verify` (`verify-boilerplate`). |
| G5 | Focused, reviewable changes; relevant tests, no trivial ones (AGENTS.md) | PASS | PASS | Work splits into reviewable PRs (see Delivery slices); tests target behaviour in the spec's acceptance scenarios. |
| G6 | Package names lowercase single word matching directory (AGENTS.md) | PASS | PASS | `sharing`, `secretexport`, `secretimport`, `peercluster`, `secretsharing`. |
| G7 | Actionable, specific error messages (AGENTS.md) | PASS | PASS | Every rejection/warning/condition message names object, permission or remedy (contracts/sharing-v1alpha1-api.md, contracts/operations.md). |
| G8 | New API is alpha, gated, off by default; KEP before merge (K8s API conventions, spec Timeline) | PASS | PASS | R16; `--runtime-config` required as for all alpha groups. |
| G9 | Security boundaries not bypassable (spec SC-007) | PASS | PASS | Authz checks in storage (R3); peer identity pinned (R10); no built-in role gets `push`/`fetch`. |

No violations; Complexity Tracking left empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-cross-namespace-secret-sharing/
├── plan.md              # This file
├── research.md          # Phase 0 decisions R1–R17
├── data-model.md        # Phase 1 entities, validation, state machine
├── quickstart.md        # Phase 1 validation scenarios
├── contracts/
│   ├── sharing-v1alpha1-api.md   # resources, examples, API-server behaviour
│   ├── peer-fetch.md             # secretexports/fetch cross-cluster contract
│   ├── rbac.md                   # role changes and write-time authz checks
│   └── operations.md             # gate, flags, kubectl, metrics, events
└── tasks.md             # Phase 2 (/speckit-tasks — not created here)
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/sharing/v1alpha1/        # NEW external types: doc.go, register.go, types.go (+generated)
staging/src/k8s.io/api/roundtrip_test.go         # add group
staging/src/k8s.io/client-go/                    # generated clientset/listers/informers/applyconfigs;
                                                 #   kubernetes/scheme/register.go, kubernetes/fake/register.go
staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go   # SecretSharingControllerConfiguration
staging/src/k8s.io/kubectl/pkg/describe/describe.go                    # SecretExport/SecretImport describers
staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretexport.go       # NEW generator (+_test)
staging/src/k8s.io/kubectl/pkg/cmd/create/create_secretimport.go       # NEW generator (+_test)
staging/src/k8s.io/kubectl/pkg/cmd/create/create.go                    # register subcommands

pkg/features/kube_features.go                    # CrossNamespaceSecretSharing (Alpha 1.39)
pkg/apis/sharing/                                # NEW internal types, register, install, v1alpha1 (defaults), validation
pkg/apis/sharing/excluded.go                     # DefaultExcludedNamespaces + parser shared by apiserver & KCM
pkg/registry/sharing/
├── rest/storage_sharing.go                      # RESTStorageProvider (gets authorizer + getters)
├── secretexport/{strategy.go,storage/storage.go,storage/fetch.go}   # authz checks; fetch REST handler
├── secretimport/{strategy.go,storage/storage.go}                    # warnings; peer registration check; boundExport immutability
└── peercluster/{strategy.go,storage/storage.go}
pkg/controlplane/{instance.go,import_known_versions.go}               # wire group
pkg/controlplane/apiserver/options/                                   # --secret-sharing-excluded-namespaces
pkg/kubeapiserver/default_storage_factory_builder.go
pkg/api/testing/install.go
pkg/printers/internalversion/printers.go                              # table columns (+_test)
pkg/controller/secretsharing/                    # NEW controller
├── controller.go            # informers, queues, indexers, event handlers, Run
├── sync_import.go           # local + remote import reconcile
├── sync_export.go           # push fan-out + export status
├── membership.go            # isConsumer / push eligibility
├── render.go                # key selection, mapping, Secret/ConfigMap rendering, size check
├── ownership.go             # owner annotation, adoption, conflict decisions
├── remote.go                # PeerCluster clients, token cache, redirect refusal, error mapping
├── metrics/metrics.go
└── config/{types.go,v1alpha1/{defaults.go,conversion.go}}
pkg/controller/apis/config/{types.go,v1alpha1/defaults.go}            # embed SecretSharingController config
cmd/kube-controller-manager/names/controller_names.go                 # SecretSharingController
cmd/kube-controller-manager/app/secretsharing.go                      # NEW descriptor (requiredFeatureGates)
cmd/kube-controller-manager/app/controller_descriptor.go              # register
cmd/kube-controller-manager/app/options/secretsharingcontroller.go    # NEW flags
cmd/kube-controller-manager/app/options/options.go
cmd/kube-apiserver/app/aggregator.go             # group priority
hack/lib/init.sh                                 # KUBE_AVAILABLE_GROUP_VERSIONS
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/{policy.go,controller_policy.go,namespace_policy.go,testdata/*}

test/declarative_validation/sharing/{secretexport,secretimport,peercluster}/
test/integration/secretsharing/                  # NEW: pull, push, rotation, lifecycle, adoption, gate-off, peer
test/integration/etcd/data.go
test/e2e/auth/secret_sharing.go                  # NEW, feature.CrossNamespaceSecretSharing
test/e2e/feature/feature.go                      # feature label
```

**Structure Decision**: Follow the in-tree new-API-group layout established by `lifecycle.k8s.io` (commit `fc558fb4e9f`) and the KCM controller layout of `pkg/controller/evictionrequest`. The registry-level authorization pattern follows `pkg/registry/rbac/*/policybased`; the create-only subresource follows `pkg/registry/core/serviceaccount/storage/token.go`.

## Design Highlights

1. **Reconcile loop (imports)** — resolve export (local lister or peer fetch) → verify `boundExport.uid` (bind once) → membership check (FR-013) → representation permission → render → ownership/adoption decision → write only if different → status/event/metrics. Failure paths never touch an existing copy.
2. **Reconcile loop (push exports)** — compute eligible namespaces (selector ∪ names, minus excluded/terminating/non-opted-in) → per namespace ownership/adoption decision and write → previously-served namespaces that no longer qualify become `listed:false` and stop updating (FR-018) → aggregate export status (rate-limited).
3. **Event fan-out** for the 60 s target: source Secret → exports → bound imports/push targets via indexers (R7).
4. **Peer path**: `PeerCluster`-only endpoints, per-peer audience tokens, redirect refusal, `metav1.Status`-only error surfacing (R10, R11, contracts/peer-fetch.md).

## Delivery slices (for /speckit-tasks)

1. API types, validation, registry, printers, RBAC (`view`/`edit`, `system:sharing:*`), gate, etcd/roundtrip tests — no controller. (US1 create/reject paths, US3 view access.)
2. Controller: local imports, rendering, ownership, GC, metrics/events, KCM config. (US1, US2, US3, US5 imports, US6.)
3. Push distribution and export status. (US4, US5 push.)
4. kubectl generators and describers. (FR-034.)
5. Peer clusters: `PeerCluster`, `fetch` subresource, remote imports. (US7.)
6. E2E and scale/latency integration test (50 imports in CI; 4,000-namespace measurement in a perf job).

## Risks

| Risk | Mitigation |
|---|---|
| Export status growth at large fan-out | 5,000-entry cap + `consumersTruncated` (R8); revisit separate consumer objects at beta. |
| KCM memory from cluster-wide Secret/ConfigMap informers | Reuse existing shared informers; no new type-wide watches. |
| GC behaviour for unknown owner kinds when gate is turned off | Integration test S12 asserts copies remain (R6). |
| Operator misconfigures peer authenticator (e.g. omits `sub` rule) | Quickstart/contract gives the exact config; handler still requires the peer username prefix; documented in KEP security section. |
| Excluded-namespace set differs between apiserver and KCM | Shared default/parser; mismatch only affects warnings. |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
