# Implementation Plan: Namespaced Admission Webhooks

**Branch**: `001-namespaced-admission-webhooks` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-namespaced-admission-webhooks/spec.md`

## Summary

Add two namespaced kinds, `NamespacedValidatingWebhookConfiguration` and `NamespacedMutatingWebhookConfiguration` (`admissionregistration.k8s.io/v1alpha1`, short names `nvwc`/`nmwc`), and two new admission plugins that call the webhooks they define. The plugins sit in the chain after their cluster-level counterparts (`MutatingAdmissionWebhook`, `ValidatingAdmissionWebhook`), so platform guardrails run first and keep their decisions. Chain-level reinvocation already re-runs every mutating plugin, which gives reinvocation across both sets with no new mechanism.

The plugins reuse the existing webhook machinery (rule/object/matchCondition predicates, `ClientManager`, `request.AdmissionReview` conversion, error mapping) and add what is new: coverage resolution (own namespace or team label, from a namespace informer), destination and credential guards, redirect and bearer-token handling, pause, protected-label checks on Namespace mutation, status/event/metric/audit reporting. A `kubectl admission pause` command and `create` subcommands round out the client side. Everything is behind the alpha gate `NamespacedAdmissionWebhooks` (default off).

## Technical Context

**Language/Version**: Go (version pinned by the repo's `.go-version`/`go.mod`).

**Primary Dependencies**: In-repo only: `k8s.io/apiserver` admission webhook packages (`plugin/webhook/{generic,mutating,validating,predicates,request,errors}`), `k8s.io/apiserver/pkg/util/webhook`, `k8s.io/client-go` informers, `k8s.io/component-base/metrics`, `k8s.io/kubectl`. No new third-party modules.

**Storage**: etcd through the generic registry (`pkg/registry/admissionregistration/...`), v1alpha1 only, so no storage migration. Credential values are never stored in these objects; Secrets are read through an informer-backed lister with a 5-minute value cache.

**Testing**: Go unit tests (`make test WHAT=...`), `test/integration/apiserver/admissionwebhook` for end-to-end behavior, API roundtrip/fuzz/compat tests (`pkg/api/testing`, `staging/.../api/testdata`), RBAC bootstrap policy fixtures, kubectl cmd tests, and a small e2e (`test/e2e/apimachinery/webhook.go`) for the alpha-gated path. Latency check: benchmark in the plugin package for the "no covering webhook" path.

**Target Platform**: kube-apiserver on Linux; `kubectl` on all supported client platforms.

**Project Type**: Kubernetes core: API types in staging, internal types/registry/validation in `pkg/`, admission plugins in `staging/src/k8s.io/apiserver`, wiring in `pkg/kubeapiserver` and `pkg/controlplane`.

**Performance Goals**: Under 1 ms added p99 when no namespaced webhook covers the request (FR-023, SC-009). Achieved by an early return on one atomic read of a precomputed index (namespace to covering webhooks) that informers rebuild on change; no per-request list or selector evaluation.

**Constraints**: Fail-closed on destination/credential changes at call time; no credential in any surface; status writes and events rate-limited; generated files via `make update` only; every new `.go` file carries the boilerplate header; staging never imports `k8s.io/kubernetes`.

**Scale/Scope**: Up to 10 webhooks per config, 10 configs per namespace (operator setting), team scope over tens of namespaces (the spec's example is 14; the design makes no assumption below hundreds).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled template (no ratified principles). The binding rules are therefore the repository's `AGENTS.md` and existing Kubernetes API conventions:

| Gate | Status |
|------|--------|
| Generated files (`zz_generated.*`, `generated.pb.go`, `generated.proto`, openapi, docs) produced by `make update`, never hand-edited | Pass. Listed as a task step, not a manual edit. |
| `go.mod`/`go.work` untouched, no new modules | Pass. No new dependencies. |
| Staging is source of truth; staging does not import `k8s.io/kubernetes` | Pass. Plugins and API live in staging. Operator flags and wiring live in `pkg/`. |
| Boilerplate header on every new `.go` file | Pass. Checked by `hack/verify-boilerplate.sh`. |
| Focused tests, no coverage padding | Pass. Tests are tied to FRs (see quickstart). |
| API conventions (alpha gated, off by default, v1alpha1, validation, status subresource) | Pass. |
| Platform guardrails unchanged with the gate off or on (G2) | Pass by ordering and protected-key rules; verified by SC-004 tests. |

Post-design re-check (after Phase 1): no violations. The one structural extension, new plugins instead of changes inside the existing webhook plugins, is recorded in Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-namespaced-admission-webhooks/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/admissionregistration/v1alpha1/
├── types.go                          # new kinds, scope, credential ref, status (generated files follow via make update)
└── register.go                       # register kinds
staging/src/k8s.io/apiserver/pkg/
├── features/kube_features.go         # NamespacedAdmissionWebhooks gate
├── admission/plugin/webhook/namespaced/
│   ├── coverage/                     # team-label index, excluded namespaces, covering-config resolution
│   ├── guard/                        # destination checks (loopback/link-local/metadata/API server), service namespace allow-list
│   ├── credential/                   # Secret reader + availability check + 5 min cache, redaction
│   ├── dispatch/                     # shared call path: redirects, error formatting, protected-key check, audit annotation
│   ├── status/                       # rate-limited status + event writer, pause evaluation
│   ├── mutating/                     # plugin "NamespacedMutatingAdmissionWebhook"
│   ├── validating/                   # plugin "NamespacedValidatingAdmissionWebhook"
│   └── metrics/
pkg/apis/admissionregistration/       # internal types, v1alpha1 conversion/defaults, validation, fuzzer
pkg/registry/admissionregistration/
├── namespacedvalidatingwebhookconfiguration/   # strategy (+status), storage, authz hooks for Team scope and credential availability
├── namespacedmutatingwebhookconfiguration/
└── rest/storage_apiserver.go         # serve kinds only when gate on
pkg/features/kube_features.go         # gate default (alpha, off) and versioned entry
pkg/kubeapiserver/options/plugins.go  # AllOrderedPlugins, RegisterAllAdmissionPlugins, DefaultOffAdmissionPlugins
pkg/kubeapiserver/options/admission.go  # team label key, excluded namespaces, per-namespace max, service allow-list
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/   # admin (write), view (read) + testdata fixtures
staging/src/k8s.io/kubectl/pkg/cmd/
├── create/                           # create nvwc / nmwc
├── admission/                        # `kubectl admission pause`
└── describe (staging/.../describe/)  # coverage, status, pause state
test/integration/apiserver/admissionwebhook/   # namespaced_*_test.go
test/e2e/apimachinery/                # alpha-gated e2e
```

**Structure Decision**: Follow the layout every existing admissionregistration kind uses (staging API, internal types, registry, bootstrap RBAC), and put the runtime in two new plugins under `webhook/namespaced/` that reuse `generic`/`predicates`/`request`. The plugins are ordered right after the cluster-level webhook plugins in `AllOrderedPlugins`; `DefaultOffAdmissionPlugins` marks them default-on (they no-op when the gate is off).

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Two new plugins instead of extending the existing webhook plugins | Existing plugins are written around cluster-scoped sources, `namespaceSelector`, and exclusion lists; ordering after cluster-level plugins and the "never turn off platform checks" property are easiest to prove with a separate stage | Extending the existing dispatchers would put team-controlled logic in the code path that platform webhooks depend on, and make the gate-off "nil latency" claim harder to guarantee |
