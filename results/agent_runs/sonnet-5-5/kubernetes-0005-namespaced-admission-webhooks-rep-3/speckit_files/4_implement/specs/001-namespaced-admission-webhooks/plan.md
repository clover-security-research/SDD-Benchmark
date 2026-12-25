# Implementation Plan: Namespaced Admission Webhooks

**Branch**: `001-namespaced-admission-webhooks` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-namespaced-admission-webhooks/spec.md`

## Summary

Add `NamespacedValidatingWebhookConfiguration` and `NamespacedMutatingWebhookConfiguration` (`admissionregistration.k8s.io/v1alpha1`, namespaced, gate `NamespacedAdmissionWebhooks`, alpha). The existing `MutatingAdmissionWebhook` and `ValidatingAdmissionWebhook` plugins gain a second hook source. Per request, an atomically swapped coverage index picks the configs that cover the request's namespace (own namespace, or team label match for `scope: Team`, with the FR-008 claim check and excluded namespaces). Their hooks are appended after the cluster-level hooks in one list, so existing ordering, re-invocation and `AdmissionReview` code is reused. New guardrails sit around the call path: bearer credentials gated by an owner-written sharing annotation on the Secret, same-host HTTPS redirects, a dial-time address guard, pause by annotation, redacted error text with 1 KiB body excerpts, status, events, metrics and audit annotations. kubectl gets `admission pause`, `create nvwc|nmwc` and a describer. See [research.md](research.md) for the decisions.

## Technical Context

**Language/Version**: Go (version pinned by the repo's `.go-version`/`go.mod`)

**Primary Dependencies**: `k8s.io/apiserver` admission webhook framework, client-go informers/listers, `k8s.io/api`, `k8s.io/kubectl` (cobra, cli-runtime). No new third-party modules.

**Storage**: etcd through the generic registry (`pkg/registry/admissionregistration/...`). Two new resources, no migration. Credential cache is in-memory.

**Testing**: `go test` via `make test`, `make test-integration` (etcd-backed apiserver), API roundtrip/fuzz, kubectl command unit tests, one alpha-tagged e2e.

**Target Platform**: kube-apiserver on Linux.

**Project Type**: Kubernetes control-plane feature spanning API types, apiserver registry, admission plugins and kubectl.

**Performance Goals**: no namespaced configs in a namespace → added p99 admission latency < 1 ms (SC-008); target is one atomic load.

**Constraints**: Generated files only via `make update`. `go.mod`/vendor unchanged. Staging must not import `k8s.io/kubernetes`. Never block admission on API writes (status is async). Credential never in any sink (SC-007).

**Scale/Scope**: ≤10 webhooks per config, ≤10 configs per namespace, a team of up to 40 namespaces on one config (SC-009).

No `NEEDS CLARIFICATION` items remain. The spec's deferred "grant format" is decided in research R4, and the "reserved-name check" is deferred (R10).

## Constitution Check

`.specify/memory/constitution.md` is the unfilled template. It defines no principles, so no constitutional gate can fail. The repository's `AGENTS.md` rules are used as the gate instead:

| Rule | Status |
|---|---|
| Generated files read-only (`zz_generated.*`, `generated.pb.go`), use `make update` | Pass. Plan hand-writes only `types.go`, `register.go`, validation, strategies. Everything else is generated |
| `go.mod`/`go.work` untouched, no `go mod tidy` | Pass. No new dependencies |
| Staging is source of truth, no `k8s.io/kubernetes` import from staging | Pass. Plugin code lives in `staging/.../apiserver`, wiring in `pkg/` |
| License header on every `.go` file | Pass (checked by `make verify`) |
| Focused changes, meaningful tests only | Pass. Tests are tied to FR/SC items (R11) |
| Actionable error messages | Pass. Error contract in `contracts/runtime-behavior.md` |

Post-design re-check: still passes. No complexity violations. The only departure from the simplest design is the annotation-based sharing grant (chosen over a new API type, R4).

## Project Structure

### Documentation (this feature)

```text
specs/001-namespaced-admission-webhooks/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api-v1alpha1.md
│   └── runtime-behavior.md
└── tasks.md             # Created later by /speckit-tasks
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/admissionregistration/v1alpha1/
├── types.go, register.go                          # new kinds, scope, secret ref, status
└── (generated: zz_generated.*, generated.pb.go, testdata fixtures)

pkg/apis/admissionregistration/
├── types.go, register.go, fuzzer/                 # internal types
├── v1alpha1/{defaults.go,conversion.go}           # defaults: scope, failurePolicy, timeout
├── validation/validation.go                       # URL, limits, pause, scope, secret ref shape
└── install/

pkg/registry/admissionregistration/
├── namespacedvalidatingwebhookconfiguration/{strategy.go,storage/}
├── namespacedmutatingwebhookconfiguration/{strategy.go,storage/}   # shortnames nvwc/nmwc, /status
└── rest/storage_apiserver.go                      # register behind gate

staging/src/k8s.io/apiserver/pkg/
├── features/kube_features.go                      # NamespacedAdmissionWebhooks
├── admission/plugin/webhook/
│   ├── namespaced/                                # NEW
│   │   ├── source.go        # informer-backed Source + coverageIndex
│   │   ├── coverage.go      # scope, team claim, exclusions, ordering
│   │   ├── accessor.go      # accessor with ns/config/webhook identity, pause
│   │   ├── credentials.go   # Secret read, TTL cache, grant matching, redactor
│   │   ├── transport.go     # redirect policy, dial guard, bearer injection
│   │   ├── status.go        # async rate-limited status + events
│   │   └── *_test.go
│   ├── generic/webhook.go                         # append namespaced hooks in Dispatch
│   ├── mutating/dispatcher.go                     # protected Namespace label check, errors, audit
│   ├── validating/{plugin.go,dispatcher.go}       # config-count limit, errors, audit
│   ├── predicates/rules/rules.go                  # exempt new kinds
│   ├── config/apis/webhookadmission/              # namespacedWebhooks config block (+v1, generated)
│   └── errors/                                    # 1 KiB body excerpt, <ns>/<config>/<webhook> prefix
├── admission/metrics/metrics.go                   # three new metrics
└── util/webhook/client.go                         # CheckRedirect/Control hooks (opt-in per client)

pkg/features/kube_features.go                      # gate registration, versioned spec
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/   # admin/edit/view rules + testdata
staging/src/k8s.io/kubectl/pkg/
├── cmd/admission/pause.go                         # + cmd.go registration
├── cmd/create/create_namespacedwebhook.go
└── describe/describe.go
test/integration/apiserver/admissionwebhook/       # US1-US7, SC-003/004
test/integration/etcd/data.go                      # storage entries
test/e2e/apimachinery/namespaced_webhook.go        # alpha e2e
```

**Structure Decision**: Kubernetes monorepo layout. API types in staging `k8s.io/api`, internal types and registry in `pkg/`, behaviour in the existing apiserver webhook plugin tree with one new `namespaced` package, CLI in staging kubectl. Generated artifacts (deepcopy, defaults, conversion, protobuf, openapi, applyconfigurations, clients, informers, listers, docs, testdata) come from `make update`.

## Delivery order (for /speckit-tasks)

1. Gate, API types, internal types, validation, registry, codegen, RBAC (US1.1 API half).
2. `namespaced` source + coverage index + generic Dispatch integration (US1, US2).
3. Ordering/re-invocation/Namespace-object guards (US3, US7).
4. Transport guardrails, credentials, grant (US4).
5. Errors, status, events, metrics, audit (US5).
6. Pause and kubectl (US6).
7. Integration/e2e/perf tests (SC-003/004/008), docs fixtures, `make verify`.

## Complexity Tracking

No constitution violations to justify.
