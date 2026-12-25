# Implementation Plan: Namespaced Admission Webhooks

**Branch**: `001-namespaced-admission-webhooks` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-namespaced-admission-webhooks/spec.md`

## Summary

Add two namespaced `admissionregistration.k8s.io/v1alpha1` kinds (`NamespacedValidatingWebhookConfiguration`, `NamespacedMutatingWebhookConfiguration`) behind the `NamespacedAdmissionWebhooks` alpha gate (v1.39, default off). The kube-apiserver's existing `MutatingAdmissionWebhook` and `ValidatingAdmissionWebhook` plugins gain a second, gated `generic.Source` (the repo already composes sources in `generic/composite_webhook_source.go`). That source resolves "which namespaced configs cover this request" from a lock-free, atomically swapped snapshot index built from config and Namespace informers. Namespaced accessors are sorted after cluster-level ones, so cluster-level mutating runs first and cluster-level validation is untouched.

The two guiding constraints (G2 guardrails unchanged, G6 bounded blast radius) are enforced structurally rather than by policy checks scattered through the code:

- **Pure addition on the decision path.** Namespaced results can only add denials in validation and can only mutate through the existing dispatcher, so they cannot override cluster-level decisions (FR-017).
- **Team coverage needs recognition (FR-010).** A namespace is in a team only if its `team` label equals the value of a `admission.k8s.io/team-recognized` annotation. That annotation is writable only with a new RBAC verb on `namespaces`, enforced by a new small admission plugin.
- **Dedicated outbound client.** A separate client manager provides a destination-policy dialer, same-host-HTTPS redirect policy, bearer injection bound to a host, and sanitized errors. It does not touch the cluster-level `ClientManager` behavior.
- **Protected Namespace state.** Namespaced accessors are post-filtered on Namespace objects (discard protected patch changes; ignore deny on protected-key updates).
- **Bounded cost.** An aggregate per-request count and time budget, plus a nil-snapshot fast path.

Operator settings (FR-031) are carried in the plugin's `AdmissionConfiguration` block, which is the repo convention for admission plugin tuning. `kubectl admission pause`, `kubectl create nvwc|nmwc` and `describe` support are added in `staging/src/k8s.io/kubectl`.

## Technical Context

**Language/Version**: Go (toolchain from `.go-version`, 1.27.x); repository's existing Kubernetes code style, no new languages.

**Primary Dependencies**: `k8s.io/apiserver` (admission, webhook plugins, `util/webhook`, audit annotations, metrics via `component-base/metrics`), `k8s.io/client-go` informers and listers, `k8s.io/api` (new v1alpha1 types, protobuf), `k8s.io/kubectl` (cobra), `k8s.io/kubernetes/pkg/registry` (generic registry), RBAC bootstrap policy. No new third-party modules (no `go mod` changes).

**Storage**: etcd via the generic registry. Two new resources, `namespacedvalidatingwebhookconfigurations` and `namespacedmutatingwebhookconfigurations`, each with a `status` subresource, stored as v1alpha1 (no migration; FR-032). Recognition, pause and publication state live in annotations on existing Namespace, config and Secret objects. No new storage kinds beyond the two.

**Testing**: Go unit tests (`make test WHAT=...`), API roundtrip, fuzz and validation tests under `pkg/apis/admissionregistration`, registry strategy tests, `test/integration/apiserver/admissionwebhook` for end-to-end coverage with real webhook servers, RBAC bootstrap policy testdata, and a kubectl cmd test. An e2e test in `test/e2e/apimachinery` is optional for alpha.

**Target Platform**: Linux kube-apiserver; kubectl on all supported platforms.

**Project Type**: Kubernetes monorepo: API types in `staging/src/k8s.io/api`, internal types and registry in `pkg/`, plugin logic in `staging/src/k8s.io/apiserver`, CLI in `staging/src/k8s.io/kubectl`.

**Performance Goals**: A request in a namespace with no covering namespaced config adds under 1 ms at p99, and the target is a single atomic load and a map lookup (SC-009, FR-033). Status writes at most one per config per 60 s. Credential cache TTL 5 min.

**Constraints**: Aggregate budget of 30 s and 50 namespaced calls per request (defaults, operator-tunable; FR-021). `timeoutSeconds` 1–30. At most 10 webhooks per config and 10 configs per namespace. Error bodies at most 1 KiB. Metric cardinality bounded. Generated files only via `make update`. Staging must not import `k8s.io/kubernetes`.

**Scale/Scope**: Up to dozens of namespaces per team, with each namespace having up to 10 configs of 10 webhooks. The coverage index is recomputed incrementally per event, not per request.

No `NEEDS CLARIFICATION` items remain; see [research.md](research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no ratified principles and there are no constitutional gates to fail. The binding rules are therefore taken from the repository's `AGENTS.md`, and the plan is checked against them:

| Rule | Status |
|------|--------|
| Generated files read-only; use `make update` | Pass. Tasks must run codegen and never hand-edit `zz_generated.*` or `generated.pb.go`. |
| No `go mod tidy`; no new modules | Pass. No new dependencies. |
| Staging is source of truth; staging never imports `k8s.io/kubernetes` | Pass. Plugin code is in `staging/src/k8s.io/apiserver`; only the registry, RBAC policy and plugin wiring sit under `pkg/` and `plugin/`. |
| Boilerplate header on every `.go` file | Pass; applies to every new file. |
| Focused, reviewable changes; non-trivial tests only | Pass. The feature is delivered in layered PR-sized slices (see research.md R-14). |
| Spec guiding constraints G2/G6 | Pass by design (see Summary); verified by SC-003–SC-006 tests. |

**Post-design re-check (after Phase 1)**: Pass. The design adds no new modules, keeps cluster-level decision paths unchanged, and places every new `.go` file in a package that already exists or in a new package that matches its directory name.

## Project Structure

### Documentation (this feature)

```text
specs/001-namespaced-admission-webhooks/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
│   ├── rest-api.md
│   ├── annotations-and-rbac.md
│   ├── admission-review-and-errors.md
│   ├── plugin-config.md
│   ├── cli.md
│   └── observability.md
├── checklists/requirements.md
└── tasks.md             # Phase 2 output (/speckit-tasks, not created here)
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/admissionregistration/v1alpha1/        # new types, register.go, generated (via make update)
pkg/apis/admissionregistration/                              # internal types, defaults, conversion, install, fuzzer
├── validation/                                              # config validation + validation_test.go
└── v1alpha1/                                                # defaults, conversion
pkg/registry/admissionregistration/
├── namespacedvalidatingwebhookconfiguration/{storage,strategy.go,authz.go}
├── namespacedmutatingwebhookconfiguration/{storage,strategy.go,authz.go}
└── rest/storage_apiserver.go                                # gate-guarded storage registration
pkg/features/kube_features.go                                # NamespacedAdmissionWebhooks (alpha 1.39)
staging/src/k8s.io/apiserver/pkg/features/kube_features.go   # gate is registered here (plugin lives in staging)
staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/
├── accessors.go                                             # namespaced accessor variant
├── generic/webhook.go                                       # compose second Source; request-level fast path
├── mutating/dispatcher.go, validating/dispatcher.go         # protected-key filter, aggregate budget, ordering
└── namespaced/                                              # new package tree
    ├── coverage/        # snapshot index, recognition, readiness gate
    ├── source/          # generic.Source for namespaced configs
    ├── client/          # destination-policy dialer, redirects, bearer injection, error sanitizer
    ├── credentials/     # Secret resolution, publication check, 5-min cache
    ├── protect/         # Namespace protected-key diff/revert
    ├── status/          # rate-limited status + event writer
    ├── metrics/         # bounded-cardinality metrics
    └── config/          # AdmissionConfiguration types (v1alpha1) + defaults + validation
plugin/pkg/admission/namespaceteamrecognition/               # new plugin gating recognition annotation writes
plugin/pkg/admission/ (plugin registration)                  # plugins.go + default-on/off list, order after existing webhooks
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/             # admin/view aggregation + testdata/*.yaml
pkg/controlplane/apiserver/                                  # wiring: informers, loopback client, post-start hook
staging/src/k8s.io/kubectl/pkg/cmd/admission/                # `kubectl admission pause`
staging/src/k8s.io/kubectl/pkg/cmd/create/                   # create_namespaced{validating,mutating}webhookconfiguration.go
staging/src/k8s.io/kubectl/pkg/describe/                     # describers
test/integration/apiserver/admissionwebhook/                 # namespaced_*_test.go
api/openapi-spec/, api/discovery/, docs generated            # via make update
```

**Structure Decision**: Extend the existing admission webhook plugins with a second `generic.Source` and a new `namespaced/` package tree, rather than adding separate admission plugins. Separate plugins would break the required ordering (namespaced after cluster-level mutating) and cross-set reinvocation (FR-025). The one genuinely separate plugin is `namespaceteamrecognition`, which needs an authorizer and only watches Namespace writes.

## Complexity Tracking

| Deviation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Separate outbound client stack (`namespaced/client`) instead of reusing `ClientManager` unchanged | Destination policy, host-bound credentials, same-host redirects and error sanitizing are security requirements specific to team-chosen URLs | Patching `ClientManager` would change cluster-level webhook behavior, violating G2 |
| New recognition plugin | FR-010 needs a cluster-level-only authorization for a label-adjacent fact | Trusting the label alone is the exact hijack the spec forbids; a new API kind adds more surface than an authorized annotation |
