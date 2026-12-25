# Implementation Plan: Namespaced Admission Webhooks

**Branch**: `001-namespaced-admission-webhooks` (no branch created by this step) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-namespaced-admission-webhooks/spec.md`

**Note**: This plan was produced by `/speckit-plan`. Decisions that the spec left to planning are recorded in [research.md](./research.md) with their rationale and alternatives.

## Summary

Add two namespaced admission configuration kinds, `NamespacedValidatingWebhookConfiguration` and `NamespacedMutatingWebhookConfiguration`, in `admissionregistration.k8s.io/v1alpha1`. A namespaced configuration's webhooks cover either its own namespace (`scope: Namespace`) or every namespace that carries the same team label value (`scope: Team`). Coverage is computed by the API server from informer caches, so new and relabeled namespaces are covered without any edit to the configuration.

The technical approach follows the existing cluster-level webhook path rather than replacing it:

- Two new admission plugins, `NamespacedMutatingAdmissionWebhook` and `NamespacedValidatingAdmissionWebhook`, reuse the cluster-level dispatch, rule matching, match conditions, TLS and service resolution. They are inserted into the ordered plugin chain so that namespaced mutation runs after cluster-level mutation (FR-021) and namespaced validation sees the final object (FR-023).
- Namespaced-only concerns are added around that path: coverage resolution, a bearer credential read from a Secret with a 5-minute cache, a redirect policy that never forwards the token to another host, a pause annotation, a status subresource, events, audit annotations and metrics.
- The API kinds, validation, REST storage and generated code are added the same way `MutatingAdmissionPolicy` and `ValidatingWebhookConfiguration` are built today.
- The feature gate `NamespacedAdmissionWebhooks` is alpha in 1.38, default off. It gates the admission plugins (the call path). The API kinds stay served so that namespace deletion can clean up stored configurations (see research.md, R-2).

## Technical Context

**Language/Version**: Go 1.27.0 (`go.mod`)

**Primary Dependencies**: Existing in-tree packages only. `k8s.io/apiserver` admission webhook plugin (`staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook`), `k8s.io/client-go` (informers, listers, `tools/record`), `k8s.io/api`. No new third-party module is planned; if one becomes necessary, use `hack/pin-dependency.sh` and `hack/update-vendor.sh`.

**Storage**: Existing etcd-backed registry. Two new resources under `admissionregistration.k8s.io/v1alpha1`, each with a `status` subresource. No new storage backend and no migration (FR-042).

**Testing**: `make test WHAT=./staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/...` and `make test WHAT=./pkg/apis/admissionregistration/...` for unit tests; `make test-integration WHAT=./test/integration/apiserver/admissionwebhook` for integration; `test/e2e/apimachinery` for end-to-end cases run with the repository's e2e harness.

**Target Platform**: Linux `kube-apiserver`. No node, kubelet or controller-manager change.

**Project Type**: Kubernetes core: API server admission feature with a new API surface, an alpha feature gate, and a `kubectl` printing change.

**Performance Goals**: SC-002. For a request in a namespace with no covering configuration, the added latency is an O(1) lookup in an in-memory coverage index, held under 1 ms at p99. A covered request adds one webhook call plus at most one cached Secret read per call.

**Constraints**:
- Credential values never appear in any object, status, event, audit annotation or error (FR-017, FR-026).
- A credential is cached for at most 5 minutes (FR-020).
- Redirects are followed up to 3 hops and never to a host other than the configured one (FR-018).
- Cluster-level webhooks, admission policies and Pod Security Admission are untouched (FR-024, FR-031).
- Gate off: calls stop, stored objects are kept and ignored (FR-040, FR-041).

**Scale/Scope**: About 40 namespaces per team (SC-001). Up to 10 configurations per namespace and 10 webhooks per configuration (FR-005). Cluster namespace count is not bounded by the spec; the coverage index must stay linear in namespaces and configurations.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholders such as `[PRINCIPLE_1_NAME]`), so it defines no principles to gate against. The gates below use the repository rules in `AGENTS.md`, which are the binding project constraints. This is flagged for the user: the constitution should be ratified before the implementation phase.

| Gate (source) | Status | How this plan meets it |
|---|---|---|
| Generated files are never hand-edited; use `make update` (AGENTS.md) | PASS | Deepcopy, conversion, defaults, OpenAPI, protobuf, clientset, listers and informers, swagger docs and the API rule files are regenerated with `make update`. |
| `go.mod`/`go.work` are generated; no `go mod tidy` (AGENTS.md) | PASS | No new module is planned. Any dependency change goes through `hack/pin-dependency.sh` and `hack/update-vendor.sh`. |
| Staging is the source of truth for `k8s.io/*`; staging never imports `k8s.io/kubernetes` (AGENTS.md) | PASS with a check | The API types go in `staging/src/k8s.io/api`, the client in `staging/src/k8s.io/client-go`, and the plugin and metrics in `staging/src/k8s.io/apiserver`. Only the kube-apiserver wiring (`pkg/kubeapiserver/options`, `pkg/registry`, `pkg/apis`) lives in the main module. Checked with `hack/verify-imports.sh` through `make verify` during implementation. |
| License header on every `.go` file (AGENTS.md) | PASS | Applies to every new file; checked by `make verify`. |
| Tests added for behavior, no trivial coverage tests (AGENTS.md) | PASS | Tests are tied to spec requirements: coverage rules, redirect policy, credential handling, pause bounds, ordering, error text and the gate-off path. |
| Feature gated, alpha, default off (spec FR-040) | PASS | `NamespacedAdmissionWebhooks`, alpha in 1.38, default `false`. |
| Platform guardrails unchanged (spec FR-024, FR-031) | PASS | The new plugins only add decisions. Cluster-level plugins are not reordered relative to each other, and the pause never skips a cluster-level plugin. Covered by an integration test that compares outcomes with and without namespaced configurations. |
| Team cannot read credential values (spec FR-017, SC-005) | PASS | Values are read by the API server's own client, never returned through the API, and redacted from errors. Covered by tests that read the configuration, status, events and audit as a team admin. |
| No unresolved `NEEDS CLARIFICATION` remains in Technical Context | PASS | All unknowns are resolved in research.md (R-1 to R-15). |

**Initial gate result**: PASS (no unjustified violations).

**Post-design re-check**: PASS. Data model, contracts and quickstart follow the same constraints. No Complexity Tracking entry is needed.

## Project Structure

### Documentation (this feature)

```text
specs/001-namespaced-admission-webhooks/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output: decisions R-1 to R-15
├── data-model.md        # Phase 1 output: kinds, fields, validation, derived state
├── quickstart.md        # Phase 1 output: runnable validation guide
├── contracts/           # Phase 1 output
│   ├── api.md           # API kinds, fields, status, annotations, flags
│   ├── webhook-call.md  # Outgoing AdmissionReview call and its failure modes
│   └── reporting.md     # Error text, events, audit annotation, metrics
├── checklists/
│   └── requirements.md  # Spec quality checklist (existing)
└── tasks.md             # Phase 2 output (/speckit-tasks, NOT created here)
```

### Source Code (repository root)

The paths below are the ones this feature touches. Each one already exists unless marked **new**. The existing `ValidatingWebhookConfiguration` and `MutatingAdmissionPolicy` code is the model for each addition.

```text
staging/src/k8s.io/api/admissionregistration/v1alpha1/
├── types.go                                    # + NamespacedValidatingWebhookConfiguration(+List,+Status), NamespacedMutatingWebhookConfiguration(+List,+Status), scope, credential ref
├── register.go                                 # + kind registration
└── generated.proto / zz_generated.*            # regenerated: make update

staging/src/k8s.io/client-go/                   # regenerated clientset, informers, listers, applyconfigurations (make update)

staging/src/k8s.io/apiserver/pkg/features/kube_features.go   # + NamespacedAdmissionWebhooks (alpha 1.38)

staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/
├── namespaced/                                 # new: shared namespaced logic (not exported to other modules)
│   ├── coverage.go                             # new: coverage index (team label -> namespaces, config -> namespaces)
│   ├── coverage_test.go                        # new
│   ├── credential.go                           # new: Secret read, 5-minute TTL cache, redaction
│   ├── credential_test.go                      # new
│   ├── pause.go                                # new: pause annotation evaluation
│   ├── pause_test.go                           # new
│   ├── redirect.go                             # new: 3-hop, same-host-only redirect policy
│   └── redirect_test.go                        # new
├── mutating/
│   ├── namespaced_plugin.go                    # new: NamespacedMutatingAdmissionWebhook admission plugin
│   └── namespaced_plugin_test.go               # new
└── validating/
    ├── namespaced_plugin.go                    # new: NamespacedValidatingAdmissionWebhook admission plugin
    └── namespaced_plugin_test.go               # new

staging/src/k8s.io/apiserver/pkg/admission/metrics/metrics.go   # + duration histogram, rejection counter, paused gauge (FR-039)

pkg/apis/admissionregistration/
├── types.go, register.go, install/             # internal types and registration (mirror cluster-level kinds)
├── v1alpha1/                                   # defaults for timeout, failure policy, scope
└── validation/
    ├── namespaced_validation.go                # new: FR-004, FR-006, FR-015, FR-016 (Secret marker), FR-029 (pause), FR-005 (limits)
    └── namespaced_validation_test.go           # new

pkg/registry/admissionregistration/
├── namespacedvalidatingwebhookconfiguration/   # new: strategy, storage, status strategy
├── namespacedmutatingwebhookconfiguration/     # new: strategy, storage, status strategy
├── namespacedwebhookcoverage/                  # new: read-only coverage view (FR-034, R-15)
└── rest/storage_apiserver.go                   # + register both kinds (always served, see R-2)

pkg/kubeapiserver/options/plugins.go            # + two plugins in AllOrderedPlugins and DefaultOffAdmissionPlugins
pkg/kubeapiserver/options/admission.go          # + team label key, excluded namespaces, per-namespace limit flags (FR-043)
pkg/kubeapiserver/admission/initializer.go      # + wire informers, namespace lister, Secret client, event recorder

pkg/printers/internalversion/printers.go        # + columns: covered namespaces, last error, paused
pkg/generated/openapi/                          # regenerated (make update)

test/integration/apiserver/admissionwebhook/
├── namespaced_coverage_test.go                 # new: US1, SC-001, SC-006
├── namespaced_failure_test.go                  # new: US2, FR-025 to FR-028
├── namespaced_ordering_test.go                 # new: US3, FR-021 to FR-023
├── namespaced_credential_test.go               # new: US4, FR-015 to FR-020, SC-005
├── namespaced_pause_test.go                    # new: US5, FR-029 to FR-031
├── namespaced_audit_test.go                    # new: US6, FR-032, FR-037, FR-038
└── namespaced_gate_test.go                     # new: FR-040, FR-041, SC-007

test/e2e/apimachinery/namespaced_webhook.go     # new: end-to-end team flow with a real webhook server
```

**Structure Decision**: The admission logic lives in a new `namespaced` subpackage under the existing webhook plugin tree in `staging/src/k8s.io/apiserver`. It is reused by the two plugin packages and does not change the cluster-level dispatchers. The API kinds follow the layout of `validatingwebhookconfiguration` and `mutatingadmissionpolicy`. Wiring stays in `pkg/kubeapiserver` and `pkg/registry`, matching how existing admission plugins are registered.

## Complexity Tracking

> No Constitution Check violations need justification.

Two choices are above the simplest option and are recorded here for review:

| Choice | Why needed | Simpler alternative rejected because |
|---|---|---|
| A separate coverage index (R-3), maintained from namespace and configuration events | SC-002 requires under 1 ms p99 for uncovered namespaces, and team coverage depends on namespace labels that change without touching the configuration | Scanning all namespaced configurations and all namespaces on each request grows with cluster size and misses the latency budget |
| Dedicated HTTP client for namespaced calls with a custom redirect policy (R-6) | FR-018 requires a redirect to another host to fail the call. The cluster-level client does not expose a redirect policy | Reusing the cluster-level client would follow cross-host redirects, which can carry the bearer token to a host the team did not configure |
