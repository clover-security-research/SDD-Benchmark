# Implementation Plan: Namespaced Admission Webhooks

**Branch**: `001-namespaced-admission-webhooks` (spec directory name; no git branch exists yet) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-namespaced-admission-webhooks/spec.md`

**Note**: This plan was produced by the `/speckit-plan` command. Phase 0 output is [research.md](./research.md). Phase 1 output is [data-model.md](./data-model.md), [contracts/namespaced-webhook-api.md](./contracts/namespaced-webhook-api.md), and [quickstart.md](./quickstart.md).

## Summary

Let a team admin register validating and mutating webhooks for the namespaces they already administer, without a platform ticket. Two new namespaced kinds in `admissionregistration.k8s.io/v1alpha1` store the configuration. The kube-apiserver's existing webhook plugin gets a third webhook source that reads those kinds from informers. For each request it decides coverage by namespace scope or team label scope, and it feeds the same mutating and validating dispatchers that cluster-level webhooks use. Namespaced mutators always run after cluster-level ones. Write-time checks (per-namespace limits, excluded namespaces, Secret read access, pause bounds, and the audit key length) run in the registry. The whole feature sits behind the alpha gate `NamespacedAdmissionWebhooks`, which is off by default. Design decisions are in [research.md](./research.md). Two of them deviate from the PRD or add a restriction, and the final section of this plan lists them for review.

## Technical Context

**Language/Version**: Go, the toolchain the repository's root `go.mod` pins. No version change.

**Primary Dependencies**: In-tree only: `k8s.io/apiserver` webhook plugin (`staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/`), `k8s.io/api` admissionregistration types, `k8s.io/client-go` informers, listers and `tools/record`. No new third-party dependency is planned. If one becomes necessary, it goes through `hack/pin-dependency.sh` and `hack/update-vendor.sh`.

**Storage**: etcd, through the existing generic registry. New resources, so no storage migration (FR-050). Stored objects survive a gate-off restart (FR-049).

**Testing**: Go unit tests next to each changed file, run with `make test WHAT=<package> GOFLAGS=-v`. Integration tests under `test/integration`, run with `make test-integration WHAT=<package>`. End-to-end checks under `test/e2e` for the user-visible scenarios. Exact package paths are fixed in the tasks phase.

**Target Platform**: Linux kube-apiserver. A single cluster (Assumptions: not a multi-cluster feature).

**Project Type**: Kubernetes API server feature: new API kinds, an admission plugin extension, registry storage, and generated clients. kubectl support is a follow-up change (research R14).

**Performance Goals**: SC-003. Added admission latency for requests in namespaces with no namespaced configs must be under 1 ms at p99. The design meets this with one check on an in-memory index, and it returns at once when no namespaced config exists (research R3).

**Constraints**:
- Alpha, behind `NamespacedAdmissionWebhooks`, off by default (FR-047).
- Limits: 10 namespaced configs of each kind per namespace, 10 webhooks per config, timeout 1 to 30 seconds, 3 redirects, 1 KiB of response body in errors, 5-minute Secret cache, 30-minute pause maximum (FR-007, FR-009, FR-025, FR-027, FR-033, FR-039).
- Secret values never appear in any readable object, event, audit record, or error (FR-026).
- Guardrail decisions unchanged (SC-004, FR-032).
- Audit annotation keys must be valid (research R11).

**Scale/Scope**: Up to 40 namespaces per team (spec US2). Each namespace holds up to 10 configs of each kind, and each config holds up to 10 webhooks. Cluster-wide, the index covers every namespace that has a config. Namespace count is not bounded by this feature.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: every principle and governance section holds a placeholder such as `[PRINCIPLE_1_NAME]`. It therefore defines no gates. The gates below come from the repository's `AGENTS.md`, which the plan applies in its place.

| Gate | Source | Status |
|---|---|---|
| Generated files (`zz_generated.*`, `generated.pb.go`) are not hand-edited; regenerated with `make update` | AGENTS.md | PASS. API types, deepcopy, conversion, defaults, protobuf, OpenAPI, clientset, informers and listers are all regenerated. |
| `go.mod`/`go.work` are not changed by `go mod tidy`; any dependency change goes through `hack/pin-dependency.sh` and `hack/update-vendor.sh` | AGENTS.md | PASS. No new dependency is planned. |
| Staging is the source of truth for `k8s.io/*`; `staging/` never imports `k8s.io/kubernetes` | AGENTS.md | PASS. Plugin, client, and metrics code lives in `staging/src/k8s.io/apiserver/`. Only `pkg/` (registry, validation, features wiring) imports from staging. |
| Every new `.go` file carries the license header from `hack/boilerplate/boilerplate.go.txt` | AGENTS.md | PASS by plan. Enforced by `make verify`. |
| Tests cover behaviour; no tests added only for coverage | AGENTS.md | PASS by plan. Each functional group maps to test files in the tasks phase. |
| Comments explain why, not what | AGENTS.md | Applies to implementation. |
| New packages are lowercase single words | AGENTS.md | PASS. New packages: `team` (under `webhook/predicates/`), and the two registry packages `namespacedvalidatingwebhookconfiguration` and `namespacedmutatingwebhookconfiguration`. |
| Alpha only; no storage migration; no beta surface | Spec FR-050 | PASS. |
| Guardrail decisions unchanged with namespaced configs present | Spec FR-032, SC-004 | PASS by design: namespaced webhooks run after cluster-level ones and never skip them (research R2, R7). Verified by a decision-equivalence test. |

**Post-design re-check**: PASS. The data model, contract, and research introduce no violations of the AGENTS.md gates. The two deviations below are spec-level decisions, not constitution violations, so Complexity Tracking stays empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-namespaced-admission-webhooks/
├── spec.md
├── plan.md                  # This file
├── research.md              # Phase 0 output
├── data-model.md            # Phase 1 output
├── quickstart.md            # Phase 1 output
├── contracts/
│   └── namespaced-webhook-api.md
├── checklists/
│   └── requirements.md
└── tasks.md                 # Phase 2 output (/speckit-tasks), not created by this step
```

### Source Code (repository root)

Paths are real and grouped by layer. Generated files are listed so their regeneration is planned, not hand-edited.

```text
# API types (versioned)
staging/src/k8s.io/api/admissionregistration/v1alpha1/
├── types.go                           # + NamespacedValidatingWebhookConfiguration, NamespacedMutatingWebhookConfiguration,
│                                      #   NamespacedValidatingWebhook, NamespacedMutatingWebhook, NamespacedWebhookClientConfig,
│                                      #   NamespacedSecretKeyRef, NamespacedWebhookConfigurationStatus
├── register.go                        # + AddKnownTypes entries
└── (generated, via make update) generated.pb.go, generated.proto, zz_generated.deepcopy.go,
                                       zz_generated.model_name.go, zz_generated.prerelease-lifecycle.go,
                                       types_swagger_doc_generated.go

# Internal types, conversion, defaults, validation
pkg/apis/admissionregistration/
├── types.go                           # internal mirror of the new kinds
├── register.go                        # internal AddKnownTypes
├── v1alpha1/
│   ├── defaults.go                    # scope=Namespace, failurePolicy=Fail, timeoutSeconds=10, reinvocationPolicy=Never
│   ├── register.go
│   └── (generated) zz_generated.conversion.go, zz_generated.defaults.go, zz_generated.validations.go
└── validation/
    ├── validation.go                  # + ValidateNamespacedValidatingWebhookConfiguration, ...Mutating..., update rules
    └── namespaced_validation_test.go  # field rules: exclusivity, https, timeout range, webhook count, pause bounds

# Registry (storage, strategy, status)
pkg/registry/admissionregistration/
├── rest/storage_apiserver.go          # + wire both kinds in v1alpha1Storage behind ResourceEnabled and the gate
├── namespacedvalidatingwebhookconfiguration/
│   ├── strategy.go                    # namespace scope, per-namespace count, excluded namespace, pause on change, audit key length
│   ├── strategy_test.go
│   └── storage/storage.go             # main + status REST, authorization for authSecretRef (research R4)
└── namespacedmutatingwebhookconfiguration/
    ├── strategy.go
    ├── strategy_test.go
    └── storage/storage.go

# Feature gate
staging/src/k8s.io/apiserver/pkg/features/kube_features.go
                                       # + NamespacedAdmissionWebhooks (alpha, default off)

# Admission plugin: source, coverage, call path, ordering
staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/
├── generic/
│   ├── namespaced_source.go           # new Source over namespaced-config informers (research R2, R3)
│   ├── namespaced_source_test.go
│   ├── webhook.go                     # SetExternalKubeInformerFactory: add the new informers; ShouldCallHook: pause + coverage
│   ├── composite_webhook_source.go    # place namespaced webhooks last regardless of staticOrder
│   └── composite_webhook_source_test.go
├── predicates/team/                   # new package: team-label coverage matcher (research R3)
│   ├── matcher.go
│   └── matcher_test.go
├── mutating/plugin.go                 # wire the namespaced source and its ordering
├── validating/plugin.go               # same for validating
└── config/apis/webhookadmission/      # + teamLabelKey, excludedNamespaces, maxNamespacedConfigsPerNamespace
    ├── types.go
    └── v1/ (generated) types.go, defaults.go, zz_generated.*

# Client, credential, errors
staging/src/k8s.io/apiserver/pkg/util/webhook/
├── client.go                          # HookClient: bearer wrapper, CheckRedirect limit 3, Authorization kept on redirect (R6)
├── secretref.go                       # new: 5-minute cache of Secret values, read by the apiserver's own client (R5)
├── secretref_test.go
├── error.go                           # error text with 1 KiB body, status, and redaction (FR-039, FR-040)
└── error_test.go

# Observability and audit
staging/src/k8s.io/apiserver/pkg/admission/metrics/metrics.go
                                       # + duration histogram, rejection counter, paused gauge (R10)
staging/src/k8s.io/apiserver/pkg/admission/audit.go
                                       # + namespaced-webhook annotation per call (R11)

# Generated clients and informers (via make update)
staging/src/k8s.io/client-go/
├── kubernetes/typed/admissionregistration/v1alpha1/   (clients for the new kinds)
├── informers/admissionregistration/v1alpha1/          (informers)
└── listers/admissionregistration/v1alpha1/            (listers)
pkg/generated/openapi/                                 (OpenAPI definitions)
api/                                                   (API rule and discovery files, if they change)

# Integration and end-to-end tests
test/integration/                  # registry and admission behaviour, gate on and off, ordering, pause, status
test/e2e/                          # user stories 1 to 6 against a real cluster

# kubectl (follow-up change, research R14)
staging/src/k8s.io/kubectl/pkg/cmd/create/   # nvwc, nmwc subcommands
staging/src/k8s.io/kubectl/                  # admission pause command group
```

**Structure Decision**: Extend the existing admission webhook machinery rather than build a parallel one. The new kinds follow the cluster-level kinds' layout. The call path is a third webhook source that the existing dispatchers consume. The pause, coverage, secret, metrics and audit pieces are additions to the existing packages, with the one new package `predicates/team` and a new file for the Secret cache. Nothing is moved or renamed.

## Delivery Sequence

Work proceeds in this order. The tasks phase breaks each step into tasks.

1. **Types and generation**: API kinds, internal types, defaults, the gate, and the `make update` output. Tests: field validation.
2. **Registry**: the two kinds, status subresource, per-namespace count, excluded namespaces, Secret authorization on write, pause validation on change, audit key length. Tests: strategy and registry unit tests, plus write-time integration tests.
3. **Coverage and source**: the namespace-aware index, the team predicate, the new source, and the ordering change. Tests: coverage table tests, ordering tests, and the guardrail decision-equivalence test (SC-004).
4. **Call path**: pause in `ShouldCallHook`, the bearer wrapper and Secret cache, the redirect limit, and error formatting with redaction. Tests: call-path tests against an `httptest` TLS server.
5. **Observability**: status writes (coalesced), events, metrics, and the audit annotation. Tests: metrics and audit assertions, and a check that no Secret value appears in status, events, audit, or errors (SC-007).
6. **Integration and e2e**: user stories 1 to 6, the gate-off check, and the rotation check (SC-008).
7. **kubectl**: separate follow-up change.

## Risks and Open Items for Review

Each item below is a decision the reviewer can overturn. Items 1 and 2 need an explicit decision before merge.

1. **Audit key length (research R11)**: The spec's audit key can exceed the 63-character limit on the name part of a qualified name. The plan refuses, at write time, a config whose `<namespace>.<config>.<webhook>` is too long. This restricts users the spec does not mention. The alternatives are a different key format or a truncated key with a hash. This needs a decision.
2. **Credential forwarding on redirects (research R6)**: The bearer value is kept across redirects to other hosts, as FR-022 and US3 scenario 4 require. This sends the platform Secret to a host the endpoint owner chooses. FR-024 already accepts that trust model, but SIG Auth should confirm it before beta.
3. **Pause scope (research R7)**: A pause skips only the paused config's own webhooks, not cluster-level ones. This deviates from the PRD's literal wording, as the spec's Assumptions say. The design-partner call named in the spec should confirm it.
4. **Secret read at call time (research R4, R5)**: The apiserver's own identity reads the referenced Secret. Write-time authorization is the only control on which Secrets a team may reference, so the apiserver's read permission must be scoped and reviewed.
5. **Admission config reach (research R8)**: Operator settings live in the `WebhookAdmission` config. It is not yet confirmed that the REST storage provider can read them. The fallback is an options struct, described in R8.
6. **Metric cardinality (research R10)**: The `namespace` label multiplies series by namespace, config, and webhook. The spec requires it, so the plan keeps it. A series budget should be set before beta.
7. **Gate release number (research R12)**: The alpha entry needs the current development release. The highest entry in the feature tables is 1.38, so the release must be confirmed when the gate is added.
8. **Status write rate (research R9)**: Status writes are coalesced to at most every 30 seconds per config, plus changes in error or pause. Load should be measured in the integration phase.
9. **Ordering and reinvocation with a third source (research R2)**: The change to `composite_webhook_source.go` must leave output unchanged for clusters without namespaced configs (SC-004). The tests in step 3 check this.

## Complexity Tracking

> No constitution violations to justify. The table is empty.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| — | — | — |
