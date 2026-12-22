# Implementation Plan: Namespaced Admission Webhooks

**Branch**: `001-namespaced-admission-webhooks` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/001-namespaced-admission-webhooks/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

This feature adds two namespaced kinds, `NamespacedValidatingWebhookConfiguration` (`nvwc`) and `NamespacedMutatingWebhookConfiguration` (`nmwc`), to `admissionregistration.k8s.io/v1alpha1`. It also adds one new admission plugin, `NamespacedAdmissionWebhook`, which calls team webhooks for requests in the namespaces they cover. Everything is behind the alpha gate `NamespacedAdmissionWebhooks`.

The plugin sits after `ValidatingAdmissionWebhook` and before `ResourceQuota`. Its `Admit` therefore runs after all cluster-level mutation, and its `Validate` runs alongside every cluster-level validator on the final object. It reuses the existing mutating and validating webhook dispatchers through a small interface refactor.

The security gaps the spec closes are handled at three points:
- **Write time**: an in-plugin configuration guard covers Team-scope authorization in every team namespace, same-team services, shared-credential markings, and limits.
- **Connect time**: a dialer that checks the resolved IP, plus redirect, HTTPS and credential-host rules.
- **Patch time**: a mutation guard that authorizes the change as the config's recorded last author, keeps object identity fixed, and restricts Namespace edits to non-reserved labels and annotations.

kubectl gains `create nvwc|nmwc`, `admission pause` and describers. Audit annotations, bounded-cardinality metrics, and system-written status and events give teams their own diagnostics. Full rationale: [research.md](./research.md).

## Technical Context

**Language/Version**: Go 1.27 (`go.mod`), Kubernetes main at `d576041686e` (`DefaultKubeBinaryVersion` 1.38. Release target per spec is v1.39, see R4)

**Primary Dependencies**: in-repo only. `k8s.io/apiserver` admission framework (`plugin/webhook/{generic,mutating,validating,predicates,request,errors}`), `k8s.io/apiserver/pkg/util/webhook` (client manager, service resolver, egress), `k8s.io/client-go` (informers, events), `k8s.io/component-base` (feature gates, metrics), apiserver CEL `matchconditions`. No new third-party dependencies (no `hack/pin-dependency.sh` needed).

**Storage**: etcd through the generic registry (`pkg/registry/admissionregistration/namespaced{validating,mutating}webhookconfiguration`). No storage migration (alpha). Credential values are held only in memory (≤ 5 min TTL).

**Testing**: `go test` via `make test` (unit), `make test-integration` (`test/integration/apiserver/admissionwebhook`, `test/integration/etcd`), e2e in `test/e2e/apimachinery` with `framework.WithFeatureGate`, `make verify` (codegen, openapi, feature list, boilerplate, API rules).

**Target Platform**: kube-apiserver on Linux. kubectl on all supported client platforms.

**Project Type**: Kubernetes API extension. Server-side admission plugin, REST registry, client tooling. Monorepo with staging modules.

**Performance Goals**: under 1 ms p99 added admission latency for requests in namespaces with no covering namespaced hooks (SC-006), at 2,300 namespaces and around 500 configs. No API write on the request path (status flushes are async, ≥ 10 s per config).

**Constraints**: ≤ 20 namespaced hooks per type per request; ≤ 30 s namespaced time per phase; ≤ 3 redirects; 1 KiB body excerpt; metric labels without namespace, config or webhook names; generated files edited only through `make update`; staging must not import `k8s.io/kubernetes`.

**Scale/Scope**: ≤ 10 configs per kind per namespace (configurable), ≤ 10 webhooks per config, Team scope up to around 40 namespaces per team. Alpha covers kube-apiserver built-in and CRD resources, not aggregated API servers (R22).

No NEEDS CLARIFICATION items remain. All were resolved in [research.md](./research.md) (R1–R23). Spec interpretations are flagged there.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template and defines no principles. The binding project rules are in `AGENTS.md`, so these gates are used instead:

| # | Gate (from AGENTS.md) | Pre-research | Post-design | How the design complies |
|---|---|---|---|---|
| G1 | Generated files read-only (`zz_generated.*`, `generated.pb.go`, clients, openapi) | PASS | PASS | Only `types.go`, `doc.go`/`register.go` and hand-written defaults/validation are edited. Everything else comes from `make update` (contracts/api-types.md header). |
| G2 | `go.mod`/`go.work` generated; no `go mod tidy` | PASS | PASS | No new external dependencies. |
| G3 | Staging is the source of truth; no `k8s.io/kubernetes` imports from staging | PASS | PASS | The plugin is in `k8s.io/apiserver`. The RBAC escalation checker is injected from `pkg/kubeapiserver/admission` through an initializer (R11). Without it, the plugin fails closed. |
| G4 | Boilerplate header on every `.go` file | PASS | PASS | Required for all new files listed below. `make verify` (`verify-boilerplate`) enforces it. |
| G5 | Focused, reviewable changes | PASS | PASS | Split into the PR series below. The dispatcher refactor lands first with no behaviour change. |
| G6 | Relevant tests, no trivial coverage tests | PASS | PASS | Tests target security properties (SC-007), coverage semantics and regressions (R23). |
| G7 | Comments explain "why"; errors are actionable | PASS | PASS | Error texts are specified (contracts/api-types.md, runtime-behavior.md §3) and name the field, the failed condition, and the allowed range. |
| G8 | Packages lowercase, single word, match directory | PASS | PASS | New package `namespaced`. Config API package `namespacedwebhookadmission` follows the existing `webhookadmission`. Registry packages follow the existing `validatingwebhookconfiguration` naming. |

No violations, so Complexity Tracking is empty except for one justified structural choice, listed below.

## Project Structure

### Documentation (this feature)

```text
specs/001-namespaced-admission-webhooks/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/
│   ├── api-types.md         # Go API shapes, REST surface, validation errors
│   ├── plugin-config.md     # NamespacedWebhookAdmissionConfiguration
│   ├── kubectl.md           # create / admission pause / get / describe
│   └── runtime-behavior.md  # webhook wire contract, errors, audit, events, metrics, exemptions
├── checklists/requirements.md
└── tasks.md             # Phase 2 output (/speckit-tasks — not created here)
```

### Source Code (repository root)

```text
# API (staging is source of truth; generated files via `make update`)
staging/src/k8s.io/api/admissionregistration/v1alpha1/
├── types.go                          # + Namespaced{Validating,Mutating}WebhookConfiguration[List], webhook, clientConfig, status types
├── register.go                       # + addKnownTypes
└── well_known_annotations.go         # NEW: paused-until, shared-credential markers
pkg/apis/admissionregistration/
├── types.go                          # internal mirrors
├── v1alpha1/defaults.go              # scope=Namespace, failurePolicy=Fail, timeout=10, matchPolicy=Equivalent, port=443, reinvocation=Never
├── validation/validation.go          # + ValidateNamespaced{Validating,Mutating}WebhookConfiguration[Update], pause annotation
└── fuzzer/fuzzer.go                  # + fuzz funcs for new types
staging/src/k8s.io/api/testdata/HEAD/ # regenerated round-trip fixtures

# Registry
pkg/registry/admissionregistration/
├── namespacedvalidatingwebhookconfiguration/{strategy.go,strategy_test.go,doc.go,storage/storage.go,storage/storage_test.go}  # NEW
├── namespacedmutatingwebhookconfiguration/{...same...}                                                                    # NEW
└── rest/storage_apiserver.go         # v1alpha1Storage: install when gate on + resource enabled
pkg/printers/internalversion/printers.go  # table columns NAME, WEBHOOKS, SCOPE, PAUSED-UNTIL, AGE
pkg/kubeapiserver/default_storage_factory_builder.go  # only if alpha-resource registration list needs it
pkg/controlplane/apiserver/options or pkg/kubeapiserver/options/admission.go  # startup check: gate on ⇒ plugin enabled

# Admission plugin (apiserver library)
staging/src/k8s.io/apiserver/pkg/features/kube_features.go   # + NamespacedAdmissionWebhooks (alpha)
staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/
├── generic/interfaces.go             # + HookMatcher, DispatchPolicy interfaces (refactor, no behaviour change)
├── mutating/dispatcher.go            # take HookMatcher/DispatchPolicy; reinvocation key param; annotator key prefix param
├── validating/dispatcher.go          # same
├── predicates/rules/rules.go         # + IsNamespacedWebhookConfigurationResource helper (not added to cluster exemption)
└── namespaced/                       # NEW package
    ├── plugin.go                     # Register, Plugin (Admit+Validate), initializer wiring, gate no-op
    ├── index.go                      # config snapshot, team index, coverage resolution, ordering, 20-cap
    ├── accessor.go                   # WebhookAccessor adapters for namespaced types (identity <ns>/<cfg>/<wh>)
    ├── exemptions.go                 # FR-013 (a)–(d)
    ├── pause.go                      # parse/validate/effective pause
    ├── guard.go                      # write-time configuration guard (FR-003/009/014/021/024)
    ├── mutationguard.go              # FR-018/019/020; EscalationChecker interface
    ├── authorcheck.go                # author authz with decision cache (FR-018, R12)
    ├── client.go                     # http client: dial guard, redirects, no env proxy, bearer RoundTripper
    ├── destination.go                # deny/allow CIDR sets, service/pod/control-plane sources
    ├── credentials.go                # Secret TTL cache, shared-marking evaluation
    ├── errors.go                     # identity-prefixed errors, categories, 1 KiB excerpt, redaction
    ├── status.go                     # async status recorder + rate-limited events
    ├── audit.go                      # annotation keys/values
    ├── budget.go                     # 30 s per-phase deadline
    ├── config/apis/namespacedwebhookadmission/{types.go,register.go,v1alpha1/{types.go,defaults.go,register.go}}  # NEW config API
    ├── config/config.go              # load + validate plugin config
    └── *_test.go
staging/src/k8s.io/apiserver/pkg/admission/metrics/metrics.go   # + namespaced webhook metrics

# kube-apiserver wiring
pkg/kubeapiserver/options/plugins.go  # register, insert after validatingwebhook, default-on
pkg/kubeapiserver/admission/initializer.go  # inject EscalationChecker (pkg/registry/rbac/validation), service CIDRs, advertise address
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go  # aggregate-to-view read, aggregate-to-admin write
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/cluster-roles.yaml  # regenerated

# kubectl
staging/src/k8s.io/kubectl/pkg/cmd/admission/{admission.go,pause.go,pause_test.go}           # NEW command group
staging/src/k8s.io/kubectl/pkg/cmd/create/create_namespacedwebhookconfiguration{,_test}.go   # NEW
staging/src/k8s.io/kubectl/pkg/cmd/cmd.go                                                    # register `admission`
staging/src/k8s.io/kubectl/pkg/cmd/create/create.go                                         # register nvwc/nmwc
staging/src/k8s.io/kubectl/pkg/describe/describe.go (+_test)                                # describers

# Tests
test/integration/apiserver/admissionwebhook/namespaced_webhook_test.go          # US1–US8 scenarios
test/integration/apiserver/admissionwebhook/namespaced_webhook_security_test.go # SC-007 (a)–(f)
test/integration/etcd/data.go                                                   # storage round-trip entries
test/e2e/apimachinery/namespaced_webhook.go                                     # alpha e2e, feature-gated
test/compatibility_lifecycle/reference/versioned_feature_list.yaml              # gate entry
hack/testdata/namespaced-webhook-admission.yaml                                 # example plugin config for quickstart
api/api-rules/violation_exceptions.list                                         # only if api-rules require (prefer zero)
```

**Structure Decision**: This follows the existing Kubernetes layout for an admission API plus plugin. Versioned API in `staging/src/k8s.io/api`, internal API and validation in `pkg/apis`, storage in `pkg/registry`, plugin logic in `staging/src/k8s.io/apiserver` next to the cluster-level webhook plugins, kube-apiserver-specific wiring in `pkg/kubeapiserver`, client UX in `staging/src/k8s.io/kubectl`. There are no new top-level directories.

### Suggested PR / commit series (keeps G5)

1. Dispatcher refactor: `HookMatcher`/`DispatchPolicy` interfaces. No behaviour change. Existing tests unchanged and passing.
2. API types, defaults, validation, fuzzer, generated code, feature gate, registry and storage, printers, RBAC bootstrap, etcd data.
3. Plugin config API and the `namespaced` plugin core: index, coverage, exemptions, pause, dispatch, limits, budget, errors, audit, metrics.
4. Security layers: write-time guard, mutation guard and escalation checker wiring, author read check, destination-guarded client, credentials.
5. Status recorder and events.
6. kubectl: create, admission pause, describe.
7. Integration, security and e2e tests, and quickstart config example.

## Phase 0: Research (complete)

See [research.md](./research.md). Key decisions:
- one plugin, positioned after `ValidatingAdmissionWebhook` (R2)
- dispatcher reuse through interfaces (R1)
- guard in admission, with a fail-startup check (R6)
- `lastSpecAuthor` in status, preserved by the status strategy (R7)
- coverage from a config snapshot plus live namespace label fallback (R8)
- write-limit rule that resists label-hijack DoS (R9)
- the FR-013(c) exemption applies to UPDATE only (R10)
- mutation guard authorized as the author, with injected RBAC escalation checks (R11)
- read-side author check (R12)
- resolve-then-dial-IP destination guard (R13)
- Secret markers and TTL cache (R14)
- redaction before truncation (R15)

## Phase 1: Design & Contracts (complete)

- Entities, validation and state transitions: [data-model.md](./data-model.md)
- Contracts: [contracts/api-types.md](./contracts/api-types.md), [contracts/plugin-config.md](./contracts/plugin-config.md), [contracts/kubectl.md](./contracts/kubectl.md), [contracts/runtime-behavior.md](./contracts/runtime-behavior.md)
- Validation guide: [quickstart.md](./quickstart.md)

### Requirement → design traceability

| FR | Where |
|---|---|
| FR-001–003 | API types, defaults, `validation.go`. Per-namespace count in guard.go (R6) |
| FR-004 | Gate, storage installation in `storage_apiserver.go`, plugin no-op (R3, R4) |
| FR-005–006 | RBAC bootstrap (R19). `lastSpecAuthor` strategy (R7) |
| FR-007–012 | index.go coverage (R8) |
| FR-013 | exemptions.go (R10) |
| FR-014, FR-017 | index.go cap, budget.go (R9) |
| FR-015–016 | Chain position (R2) |
| FR-018–020 | mutationguard.go, authorcheck.go, escalation initializer (R11) |
| FR-021–024 | guard.go, client.go, destination.go, credentials.go (R13, R14) |
| FR-025 | Reused `request/admissionreview.go` |
| FR-026 | pause.go + strategy validation (R16) |
| FR-027 | kubectl (R20) |
| FR-028–030 | errors.go, status.go (R15) |
| FR-031 | audit.go (R17) |
| FR-032 | metrics.go (R18) |
| FR-033 | Plugin config API (R5) |

### Post-design Constitution Check

Re-evaluated after Phase 1. All gates G1–G8 still PASS (table above). The design adds no external dependency, does not import `k8s.io/kubernetes` from staging, and keeps generated artifacts on `make update`.

### Risks and open items for API review

- The spec interpretations in research R6 (FR-009 on metadata-only updates), R9 (write-limit rule), R10 (FR-013(c) on CREATE), R14 (`authSecretRef` placement) and R21 (`namespaceSelector` dropped rather than rejected under non-strict validation).
- Hardening beyond the spec (R12, the author read check) may surprise authors whose role lacks `get` on some CRDs. Such hooks are skipped and the skip is reported in status.
- Pod CIDR discovery from `Node.spec.podCIDRs` adds a node informer to kube-apiserver when `podCIDRs` is not configured (R13).
- Gate version vs. the spec's "v1.39" (R4).
- Aggregated API servers are not covered in alpha (R22).

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Interface refactor of the existing mutating/validating dispatchers (not a gate violation, recorded for reviewers) | Namespaced hooks need pre-call, post-patch and error-decoration hooks while reusing the audited dispatch path | Forking ~800 lines of dispatcher code would duplicate the most security-sensitive logic and let the two copies drift (R1) |
