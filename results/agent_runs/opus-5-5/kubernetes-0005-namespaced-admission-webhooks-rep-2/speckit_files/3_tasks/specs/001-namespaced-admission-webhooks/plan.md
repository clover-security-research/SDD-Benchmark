# Implementation Plan: Namespaced Admission Webhooks

**Branch**: `001-namespaced-admission-webhooks` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-namespaced-admission-webhooks/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add two namespaced API kinds, `NamespacedValidatingWebhookConfiguration` (`nvwc`) and `NamespacedMutatingWebhookConfiguration` (`nmwc`), in `admissionregistration.k8s.io/v1alpha1` behind the alpha `NamespacedAdmissionWebhooks` gate. Two new kube-apiserver admission plugins call them. Together they let a namespace `admin` register webhooks that cover their own namespace (`scope: Namespace`) or every namespace sharing their team label (`scope: Team`).

Technical approach (details and alternatives are in [research.md](./research.md)):

- **Placement in the chain.** New plugins `NamespacedMutatingAdmissionWebhook` and `NamespacedValidatingAdmissionWebhook` sit immediately after their cluster-level counterparts. Cluster-level mutation happens first, all validators see the final object, and cross-set reinvocation reuses the existing `admission.reinvoker` (R1).
- **Dispatchers.** The existing mutating and validating dispatchers are reused through unexported options: reinvocation key, audit-annotation prefixes, error formatting, the Namespace-patch restriction and observation hooks. Cluster-level behaviour doesn't change (R2, R3).
- **Coverage.** A coverage index built from Namespace, NVWC and NMWC informers maps a request namespace to its covering configs: same namespace, plus `Team`-scoped configs in namespaces with the same team label. It skips excluded namespaces, paused configs and the webhook-config kinds, and returns immediately when no configs exist (R5, R6, R10).
- **Calling team webhooks.** Calls go through a separate `ClientManager` with no operator credentials. Its dialer checks every resolved address (no loopback, link-local, unspecified or operator-denied ranges), it allows at most 3 HTTPS-only redirects, it ignores environment proxies, and it attaches bearer tokens only to allowed hosts (R7, R8).
- **Credentials and team label.** Secrets may be referenced from the config's own namespace, or from operator shared namespaces when the Secret opts in by annotation. Changing the team label needs `assign` on `namespaceteams/<value>`, and namespaced mutation can't change protected Namespace keys (R8, R9, R16).
- **Observability.** Status is written by the API server at most once per config per 10 s. The plan also adds events, ALPHA metrics, audit annotations, a `NamespacedWebhookCoverageReview` virtual resource, and kubectl `admission pause|resume|coverage`, `create nvwc|nmwc` and describers (R14, R15, R19).
- **Operator settings.** Operators configure the feature through one versioned config file, `--namespaced-admission-webhook-config` (R13).

## Technical Context

**Language/Version**: Go, the version pinned in `.go-version` / `go.work` (repository toolchain; no change)

**Primary Dependencies**: In-repo only:
- `k8s.io/apiserver` admission and webhook machinery (`pkg/admission/plugin/webhook/{generic,mutating,validating,predicates,request}`, `pkg/util/webhook`)
- `k8s.io/api`, `k8s.io/client-go` (informers, listers, typed clients, `tools/events`)
- `k8s.io/component-base` (feature gates, metrics)
- `k8s.io/kubectl`

No new third-party modules, so no `hack/pin-dependency.sh` run is needed.

**Storage**: etcd through the generic registry (`pkg/registry/admissionregistration/...`), v1alpha1 only. `NamespacedWebhookCoverageReview` isn't persisted. Credential values are cached in API server memory for 2 minutes.

**Testing**:
- `go test` unit tests next to the code
- `make test-integration` (`test/integration/apiserver/admissionwebhook`, `test/integration/etcd`)
- e2e in `test/e2e/apimachinery` with feature-gate and alpha labels
- a `Dispatch` benchmark for SC-007
- `make verify` for codegen, boilerplate, API rules, RBAC golden files and the feature-gate list

**Target Platform**: kube-apiserver (Linux control plane) and the kubectl CLI

**Project Type**: Additions to a large Go monorepo: a new API, apiserver admission plugins, registry and CLI.

**Performance Goals**: < 1 ms added p99 admission latency for namespaces without namespaced webhooks (SC-007). This is an O(1) empty check plus map lookups per request, with no API calls on the hot path except a lister-miss fallback for brand-new namespaces.

**Constraints**:
- G2: cluster-level webhooks, VAP/MAP and PSA keep their verdicts.
- G6: a team's webhook never sees or affects other namespaces.
- No credential leak.
- No request bytes to denied destinations.
- Status writes ≤ 1 per config per 10 s per API server.
- Webhook timeout ≤ 30 s.
- Generated files only via `make update`.
- Staging must not import `k8s.io/kubernetes`.

**Scale/Scope**:
- ≤ 10 configs per namespace (configurable).
- ≤ 10 webhooks per config.
- ≤ 50 namespaced webhooks per request (configurable).
- Teams of up to 40+ namespaces.
- Clusters with thousands of namespaces.

All earlier unknowns are resolved in [research.md](./research.md); no NEEDS CLARIFICATION items remain.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template; it has no ratified principles. In its place, the binding rules from the repository's `AGENTS.md`, plus Kubernetes API and feature conventions, act as gates:

| # | Gate | Pre-research | Post-design | Evidence |
|---|---|---|---|---|
| 1 | Generated files (`zz_generated.*`, `generated.pb.go`, openapi, clients, applyconfigs) are never hand-edited | PASS | PASS | R17: all regenerated through `make update`. Hand-written surface listed under Project Structure. |
| 2 | `go.mod`/`go.work` untouched except through `hack/pin-dependency.sh` and `hack/update-vendor.sh`; no `go mod tidy` | PASS | PASS | No new dependencies. |
| 3 | Staging is the source of truth; staging doesn't import `k8s.io/kubernetes` | PASS | PASS | Plugins, coverage, transport guard and config types live in `staging/src/k8s.io/apiserver`. Kube-only wiring (registry, flag, initializer, plugin registration, RBAC) lives in `pkg/` and `plugin/`. |
| 4 | Boilerplate header on every new `.go` file | PASS | PASS | Enforced by `hack/verify-boilerplate.sh` in `make verify`. |
| 5 | Focused, reviewable changes | PASS (with phasing) | PASS | The work splits into independently reviewable PRs (see Delivery phases). |
| 6 | Relevant tests, no trivial coverage tests | PASS | PASS | R20: unit tests on security-relevant logic, one integration test per user story plus an adversarial suite, e2e for the main flows. |
| 7 | New features behind a gate; alpha APIs off by default | PASS | PASS | R4: gate default off; v1alpha1 needs `--runtime-config`. |
| 8 | Existing behaviour unchanged when the gate is off or no configs exist | PASS | PASS | R1/R2: zero-value dispatcher options; existing dispatcher tests must pass unmodified; plugins are no-ops with the gate off. |
| 9 | Error messages are actionable and specific | PASS | PASS | Exact message shapes are in [contracts/api-types.md](./contracts/api-types.md) and [contracts/webhook-call.md](./contracts/webhook-call.md). |

No violations. Deviations that need justification are listed under Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-namespaced-admission-webhooks/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── api-types.md
│   ├── webhook-call.md
│   └── operator-and-rbac.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

Hand-written changes only; generated outputs are omitted.

```text
# API types and validation
staging/src/k8s.io/api/admissionregistration/v1alpha1/
├── types.go                     # NVWC, NMWC, NamespacedWebhookCoverageReview + nested types
└── register.go                  # add kinds
pkg/apis/admissionregistration/
├── types.go                     # internal types
├── register.go
├── v1alpha1/defaults.go         # scope, failurePolicy, timeout, matchPolicy, port, reinvocationPolicy, objectSelector
├── validation/validation.go     # stateless validation (R11) + pause window (R10)
├── validation/validation_test.go
└── fuzzer/fuzzer.go

# Registry
pkg/registry/admissionregistration/
├── namespacedvalidatingwebhookconfiguration/{strategy.go,strategy_test.go,storage/storage.go}
├── namespacedmutatingwebhookconfiguration/{strategy.go,strategy_test.go,storage/storage.go}
├── namespacedwebhookcoveragereview/{rest.go,rest_test.go}
└── rest/storage_apiserver.go    # gated v1alpha1 registration; settings + informers for coverage review

# Feature gate
staging/src/k8s.io/apiserver/pkg/features/kube_features.go   # NamespacedAdmissionWebhooks
pkg/features/kube_features.go                                # versioned spec + dependency map entry

# Operator config (apiserver.config.k8s.io)
staging/src/k8s.io/apiserver/pkg/apis/apiserver/
├── types.go                     # NamespacedWebhookAdmissionConfiguration (internal)
├── v1alpha1/{types.go,defaults.go}
├── validation/validation.go
└── load/                        # loader for the config file

# Admission machinery (staging)
staging/src/k8s.io/apiserver/pkg/admission/
├── initializer/interfaces.go                  # WantsNamespacedWebhookSettings
└── plugin/webhook/
    ├── accessors.go                           # NamespacedWebhookAccessor + constructors
    ├── mutating/dispatcher.go                 # unexported dispatcherOptions (R2)
    ├── validating/dispatcher.go               # unexported dispatcherOptions (R2)
    └── namespaced/
        ├── coverage/{index.go,index_test.go}            # R5, R12
        ├── source/{source.go,source_test.go}            # informer-backed source → ordered accessors
        ├── transport/{guard.go,redirect.go,credential.go,*_test.go}   # R7, R8
        ├── credentials/{resolver.go,resolver_test.go}   # Secret GET + TTL cache + opt-in rules
        ├── nsrestrict/{patch.go,patch_test.go}          # R16
        ├── teamlabel/{authz.go,authz_test.go}           # R9
        ├── status/{writer.go,writer_test.go}            # R15 rate-limited status + events
        ├── metrics/metrics.go                           # R15
        ├── mutating/{plugin.go,plugin_test.go}          # NamespacedMutatingAdmissionWebhook
        ├── validating/{plugin.go,plugin_test.go}        # NamespacedValidatingAdmissionWebhook (+ own-kind and team-label checks)
        └── dispatch_bench_test.go                       # SC-007

# kube-apiserver wiring
pkg/kubeapiserver/options/plugins.go           # register + order + default-on
pkg/kubeapiserver/options/admission.go         # --namespaced-admission-webhook-config (or adjacent options file)
pkg/kubeapiserver/admission/initializer.go     # pass settings to plugins
pkg/controlplane/apiserver/                    # pass settings/informers to admissionregistration RESTStorageProvider

# RBAC
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go     # gated admin/view rules (R18)

# kubectl
staging/src/k8s.io/kubectl/pkg/cmd/admission/{admission.go,pause.go,coverage.go,*_test.go}
staging/src/k8s.io/kubectl/pkg/cmd/create/{create_nvwc.go,create_nmwc.go,*_test.go}
staging/src/k8s.io/kubectl/pkg/cmd/cmd.go                      # register `admission`
staging/src/k8s.io/kubectl/pkg/describe/describe.go            # describers

# Tests
test/integration/apiserver/admissionwebhook/
├── namespaced_admission_test.go        # US1, US2, US3, US6, US7, US8
├── namespaced_credentials_test.go      # US4
├── namespaced_errors_test.go           # US5
└── namespaced_adversarial_test.go      # SC-008: cross-team, excluded ns, G2 bypass, protected keys, SSRF, credential misuse
test/integration/etcd/data.go           # storage paths for new kinds
test/e2e/apimachinery/namespaced_webhook.go
test/e2e/feature/feature.go             # NamespacedAdmissionWebhooks feature label
```

**Structure Decision**: Follow the existing layout for admissionregistration features, with MutatingAdmissionPolicy (types in `staging/k8s.io/api`, internal types and validation in `pkg/apis`, registry in `pkg/registry`, gated v1alpha1 storage) as the closest precedent.
- **Staging**: reusable admission logic goes under a new `namespaced/` package tree next to the existing webhook plugins, so it can share the unexported dispatcher internals by extending them rather than copying.
- **`pkg/` and `plugin/`**: everything kube-apiserver-specific (flag, initializer wiring, plugin registration, RBAC).

## Delivery phases (PR slicing)

1. **API**: types, defaults, validation, registry, gate, storage registration, RBAC, etcd test data, `make update`. (Covers FR-001 to FR-003, FR-006, FR-032, FR-033, and the pause validation part of FR-027.)
2. **Operator config and coverage**: the config file and flag, the coverage index, and `NamespacedWebhookCoverageReview`. (FR-009 to FR-014, FR-017, FR-034.)
3. **Validating plugin**: the plugin plus dispatcher options, own-kind state checks (FR-004, FR-007, FR-008, FR-020 admission side), the team-label authz check (FR-018), and the webhook-config exemption (FR-015).
4. **Transport**: destination guard, redirects, proxy handling, and credentials (FR-005, FR-019, FR-020 call side, FR-025, FR-026).
5. **Mutating plugin**: ordering, reinvocation, and the Namespace patch restriction (FR-021 to FR-023).
6. **Observability**: status writer, events, metrics, audit annotations, and pause filtering (FR-027 to FR-031).
7. **kubectl**: `admission pause|resume|coverage`, `create nvwc|nmwc`, describers.
8. **Tests**: e2e tests and the full adversarial integration suite, followed by docs (KEP and website) outside this repo.

## Post-design Constitution Check

The gates were re-evaluated against data-model.md and contracts/. All still pass:
- No generated files are designed as hand-edited.
- No staging→`k8s.io/kubernetes` imports: the coverage review REST handler in `pkg/registry` imports the staging `coverage` package, not the other way round.
- No new modules.
- Gate-off behaviour is unchanged.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No constitution violations. Deviations from the spec text or precedent that reviewers should notice are recorded here:

| Deviation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Namespaced webhook calls ignore `HTTP(S)_PROXY` (FR-026 says "same network path") | With an env proxy the dialed address is the proxy, so FR-005 / SC-008 can't be enforced. The egress selector is still honoured. | Honouring env proxies would let a team reach denied ranges through the proxy. |
| Namespaced webhooks use a credential-free `ClientManager` instead of the cluster-level one | The cluster-level resolver hands out operator kubeconfig credentials by host, including wildcards, which would leak them to team URLs. | Sharing the client manager would leak operator credentials. |
| Separate admission plugins rather than extending the existing ones | Keeps cluster-level ordering, audit indices and reinvocation state untouched (G2). | Merging sources interleaves team and platform hooks. |
| New create-only `NamespacedWebhookCoverageReview` kind | FR-017 requires visibility of configs stored in namespaces the user may not be able to read. | Client-side listing fails for sibling namespaces the user can't view. Listing covered namespaces in status hits size limits. |
| New kube-apiserver flag and config kind | The registry and both plugins need the same operator settings (FR-034). | A per-plugin `AdmissionConfiguration` is invisible to the registry and duplicated across two plugins. |
| Gate version entry may read the current binary version (1.38) until `DefaultKubeBinaryVersion` becomes 1.39 | A spec entry newer than the binary version can't be enabled, which breaks tests. | Hard-coding 1.39 early makes the gate unusable on `main`. The entry is fixed at the version bump. |
| Enabling the gate makes team-label changes require `assign` on `namespaceteams` | FR-018 integrity of team coverage. | Leaving it open lets any namespace creator join another team (spec Security decision 3). Mitigation: operators can pick a different `teamLabelKey`. |
