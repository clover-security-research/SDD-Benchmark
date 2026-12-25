# Implementation Plan: Namespaced Admission Webhooks

**Branch**: `001-namespaced-admission-webhooks` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-namespaced-admission-webhooks/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add two namespaced kinds, `NamespacedValidatingWebhookConfiguration` and `NamespacedMutatingWebhookConfiguration`, to `admissionregistration.k8s.io/v1alpha1`, behind the alpha gate `NamespacedAdmissionWebhooks` (default off), so a namespace `admin` can register admission webhooks for the team's own namespaces.

Technical approach, from [research.md](./research.md):

- **Two new admission plugins** in kube-apiserver, each placed directly after its cluster-level counterpart. The cluster-level webhook, policy and Pod Security code paths are not changed beyond two behaviour-preserving helper extractions (R2, R3).
- **Coverage computed per request** from the target namespace's labels, using an informer-fed index; `scope: Team` is honoured only from operator-designated home namespaces bound by name and UID (R6, R7).
- **A separate, credential-free HTTP client** with a destination policy enforced on the address actually dialled, constrained redirects and a host-pinned bearer token (R9 to R11).
- **Operator settings in a file** given by a new `--namespaced-admission-webhook-config` flag (R5).
- **State-dependent write-time validation** injected into the registry strategies and shared with call-time checks (R12).
- **An in-apiserver status controller** for `status`, events and the paused gauge (R15).
- **kubectl**: `create nvwc|nmwc`, `admission pause`, describe and table output (R20).

Nobody was available for clarification. Six decisions narrow or reinterpret the spec and are marked **REVIEW** in research.md (R1, R9, R10, R11, R13, R18). The one that changes a stated fact: this tree is at **1.38**, so the gate and API types are introduced at the tree's development version, not the spec's 1.39; with 1.39 the feature could not be enabled here.

## Technical Context

**Language/Version**: Go 1.27 (`.go-version`: 1.27.4)

**Primary Dependencies**: In-repo only: `k8s.io/api`, `k8s.io/apimachinery`, `k8s.io/apiserver` (admission framework, webhook request/predicate packages, CEL match conditions, audit), `k8s.io/client-go` (generated clientset, informers, listers, event recorder), `k8s.io/component-base` (feature gates, metrics), `k8s.io/kubectl`. No new third-party modules; `go.mod`/`go.work` are not touched by hand.

**Storage**: etcd through the generic registry, at `/registry/namespacedvalidatingwebhookconfigurations/<ns>/<name>` and `/registry/namespacedmutatingwebhookconfigurations/<ns>/<name>`; stored version `v1alpha1`. Operator settings are a file on the control-plane host.

**Testing**: `go test` through `make test` (unit), `make test-integration` (`test/integration/apiserver/admissionwebhook`, `test/integration/etcd`), `make test-cmd` (kubectl), a tagged e2e in `test/e2e/apimachinery`, `make verify`.

**Target Platform**: kube-apiserver (Linux control plane); kubectl on all supported client platforms.

**Project Type**: Extension of an existing monorepo: API types, registry, API server admission plugins, operator configuration, CLI.

**Performance Goals**: SC-007: under 1 ms added admission latency at p99 for namespaces with no namespaced webhooks (target: a handful of map lookups, no allocation proportional to cluster size). Status writes at most one per config per 30 s per API server.

**Constraints**: Cluster-level admission decisions unchanged with the feature on (SC-002). No API server credential ever sent to a team endpoint (FR-021). Per-request budget of 30 s for namespaced webhooks (FR-023). Secret values never in status, events, metrics, default-verbosity logs, audit or errors (FR-020). Generated files only via `make update`.

**Scale/Scope**: Up to 10 webhooks per config and, by default, 10 configs per namespace; teams of 10–40 namespaces; clusters of thousands of namespaces. Roughly 45 functional requirements across API, admission, networking, CLI, RBAC and observability.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled template, so it defines no principles. The gates applied are the repository rules in `AGENTS.md`.

| Gate (from `AGENTS.md`) | Pre-research | Post-design | How the plan meets it |
|---|---|---|---|
| Generated files are read-only | PASS | PASS | New types carry codegen tags; `zz_generated.*`, `generated.pb.go`, clients, informers, listers, apply configurations, OpenAPI and discovery fixtures come from `make update` |
| `go.mod`/`go.work` are generated | PASS | PASS | No new dependencies |
| Staging is the source of truth; no `k8s.io/kubernetes` imports from staging | PASS | PASS | Plugins, client factory and operator config types live in `staging/src/k8s.io/apiserver`; registry, RBAC and wiring live in `pkg/`, `plugin/`; shared constants for kubectl live in `k8s.io/api` |
| Boilerplate header on every `.go` file | PASS | PASS | Checked by `make verify` |
| Changes focused and reviewable | PASS | PASS | Cluster-level admission code is touched only by two no-behaviour-change extractions; work is split into the phases below, each mergeable on its own behind the gate |
| Relevant tests, no trivial ones | PASS | PASS | Tests map to acceptance scenarios ([quickstart.md](./quickstart.md) section 3) |
| Comments explain why; errors actionable and specific | PASS | PASS | User-facing messages are fixed in [contracts/](./contracts/) |
| Packages lowercase, single word, match directory | PASS | PASS | `namespaced`, `admission` (kubectl), `namespacedwebhookconfiguration` follows existing registry naming |

No violations; Complexity Tracking is empty. Markdown files under `specs/` are Spec Kit artifacts and are outside the repository's rules on documentation files.

## Project Structure

### Documentation (this feature)

```text
specs/001-namespaced-admission-webhooks/
├── plan.md              # This file
├── research.md          # Phase 0: decisions R1-R21
├── data-model.md        # Phase 1: API objects, operator config, derived state
├── quickstart.md        # Phase 1: how to validate the feature
├── contracts/
│   ├── api-types.md             # Resources, example, write-time rejections, RBAC
│   ├── operator-config.md       # Flag, file schema, defaults, destination policy
│   ├── admission-behavior.md    # Coverage, outcomes, messages, audit, events, metrics
│   └── kubectl.md               # create, admission pause, get, describe
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks; not created here)
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/admissionregistration/v1alpha1/
├── types.go                          # + both kinds, webhook, client config, secret ref, status
├── well_known_annotations.go         # new: paused-until, paused-at, webhook-auth-*, max pause
└── register.go                       # + new kinds

pkg/apis/admissionregistration/
├── types.go                          # + internal types
├── register.go
├── v1alpha1/defaults.go              # + failurePolicy, timeoutSeconds, scope, namespaces, reinvocationPolicy
├── fuzzer/fuzzer.go
└── validation/
    ├── namespaced_validation.go      # new: stateless rules, reusing v1 webhook validators
    └── namespaced_validation_test.go

pkg/registry/admissionregistration/
├── namespacedvalidatingwebhookconfiguration/   # new: strategy.go, storage/storage.go (+ status)
├── namespacedmutatingwebhookconfiguration/     # new: same
└── rest/storage_apiserver.go                   # + gate-checked v1alpha1 storage, policy injection

staging/src/k8s.io/apiserver/pkg/features/kube_features.go   # + NamespacedAdmissionWebhooks
pkg/features/kube_features.go                                # + dependency entry

staging/src/k8s.io/apiserver/pkg/apis/apiserver/
├── types.go, v1alpha1/types.go       # + NamespacedAdmissionWebhookConfiguration
├── validation/                       # + validation of the operator file
└── load/                             # + strict loader

staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/
├── generic/webhook.go                # extraction only: rule/selector/matchCondition matching helper
├── mutating/dispatcher.go            # extraction only: patch-apply helper
└── namespaced/                       # new
    ├── settings.go                   # operator settings snapshot, file reload
    ├── policy.go                     # team, home, service, credential, limit, pause checks
    ├── index.go                      # coverage index (configs + namespaces)
    ├── accessor.go                   # compiled webhook: selectors, CEL matcher, client
    ├── client.go                     # credential-free client factory, redirects, token pinning
    ├── destination.go                # address policy, resolving dialer
    ├── secrets.go                    # TTL Secret cache, publication check
    ├── pause.go
    ├── nsobject.go                   # Namespace-object patch filter
    ├── errors.go                     # message formats, body sanitising
    ├── audit.go                      # annotation keys and values, changed-field paths
    ├── metrics.go
    ├── outcome.go                    # call outcome sink consumed by the status controller
    ├── mutating/plugin.go, dispatcher.go
    └── validating/plugin.go, dispatcher.go

staging/src/k8s.io/apiserver/pkg/endpoints/request/webhook_duration.go   # + NamespacedWebhookTracker

pkg/kubeapiserver/options/
├── plugins.go                        # register both plugins, order, default-on
└── admission.go                      # + --namespaced-admission-webhook-config
pkg/kubeapiserver/admission/          # initializer: settings, policy, enablement, service resolver
pkg/controlplane/apiserver/server.go  # post-start hook: status controller
pkg/controlplane/controller/namespacedwebhookstatus/   # new: status, conditions, events

plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go   # gated rules for admin and view
pkg/printers/internalversion/printers.go                    # table columns

staging/src/k8s.io/kubectl/pkg/
├── cmd/create/create_namespacedwebhookconfiguration.go     # nvwc, nmwc
├── cmd/admission/admission.go, pause.go                    # new command group
├── cmd/cmd.go                                              # register
└── describe/describe.go                                    # describers

test/integration/apiserver/admissionwebhook/namespaced_*_test.go
test/integration/etcd/data.go
test/e2e/apimachinery/namespaced_webhook.go
test/cmd/                                                    # kubectl create / pause cases
test/compatibility_lifecycle/reference/versioned_feature_list.yaml   # via hack/update-featuregates.sh
```

**Structure Decision**: Follow the layout every `admissionregistration` resource already uses: external types in `staging/src/k8s.io/api`, internal types and validation in `pkg/apis`, storage in `pkg/registry`, admission in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook`, wiring in `pkg/kubeapiserver` and `pkg/controlplane`. All new admission logic is confined to one new package tree, `webhook/namespaced`, so the feature can be reviewed, gated and removed as a unit.

## Design Overview

### Request path

```text
request ─▶ … ─▶ MutatingAdmissionWebhook ─▶ NamespacedMutatingAdmissionWebhook
                                                   │ 1. early exits (gate, protected, cluster-scoped, excluded)
                                                   │ 2. wait for readiness, else ServerTimeout
                                                   │ 3. coverage: index.Lookup(target namespace labels)
                                                   │ 4. per webhook: pause, rules, selector, matchConditions
                                                   │ 5. policy checks, call, apply patch, audit, outcome
        ─▶ ValidatingAdmissionPolicy ─▶ ValidatingAdmissionWebhook
        ─▶ NamespacedValidatingAdmissionWebhook (steps 1-4, concurrent calls, no patches)
        ─▶ ResourceQuota
```

Contracts for each step: [contracts/admission-behavior.md](./contracts/admission-behavior.md).

### Components and their owners

| Component | Package | Consumed by |
|---|---|---|
| Settings snapshot (file, reload) | `webhook/namespaced` | Policy, index, client factory |
| Policy (team, home, service, credentials, limit, pause) | `webhook/namespaced` | Registry strategies (write time), dispatchers (call time), status controller |
| Coverage index | `webhook/namespaced` | Both plugins, status controller (`coveredNamespaces`) |
| Client factory and destination policy | `webhook/namespaced` | Dispatchers |
| Outcome sink | `webhook/namespaced` | Status controller |
| Status controller | `pkg/controlplane/controller/namespacedwebhookstatus` | Post-start hook |

One instance of settings, policy and index is built in kube-apiserver's config and handed to the registry (`RESTStorageProvider`), the plugin initializer and the status controller.

### Security properties and where each is enforced

| Property | Spec | Enforcement point |
|---|---|---|
| Cluster-level decisions unchanged | FR-027, SC-002 | Separate plugins after the cluster ones; pause and config state are read only by the new plugins |
| Team isolation | FR-007, FR-008, SC-003 | Home designation by name + UID + label, checked at write and at every lookup |
| No self-lockout, no RBAC/quota rewriting | FR-011 | Early exit on protected resources, before coverage |
| Namespace-object changes limited | FR-013 | Result diff in `nsobject.go`; fail-open always |
| No internal destinations | FR-016, FR-017 | Resolving dialer + `Control` hook, per connection and per hop |
| No API server credentials | FR-021 | Client factory never touches `AuthenticationInfoResolver` |
| Secret only with owner consent, only to approved host | FR-018 to FR-020 | Publication annotations; token round-tripper pinned to `host:port`; single error text |
| Audit cannot be forged by a team webhook | FR-040 | Fixed `namespaced.webhook.admission.k8s.io/` key prefix |

### Delivery phases (input for `/speckit-tasks`)

Each phase is behind the gate and leaves the tree green.

1. **API and storage** (US1 foundation): feature gate, types, defaults, stateless validation, registry with `/status`, generated code, etcd and round-trip fixtures, table printers.
2. **Operator settings and policy**: config kind, loader, flag, settings snapshot, policy object, state-dependent write-time validation.
3. **Validating plugin, Namespace scope** (US1, US6 basics): helper extraction in `generic`, coverage index, accessor, client factory with destination policy, validating dispatcher, error formats, readiness, RBAC rules.
4. **Isolation hardening** (US2): protected resources, service-reference checks, redirect rules, credential-free client tests, adversarial integration tests. Ships together with phase 3.
5. **Mutating plugin** (US3): patch helper extraction, mutating dispatcher, ordering, reinvocation, request budget tracker.
6. **Team scope** (US4): home designation, team index, status conditions.
7. **Credentials** (US5): Secret cache, publication, token round-tripper.
8. **Status, events, metrics, audit** (US6, US9): outcome sink, status controller, events, metrics, audit annotations.
9. **Pause and kubectl** (US7, FR-036): annotation validation and stamping, pause evaluation, `kubectl admission pause`, `kubectl create nvwc|nmwc`, describers.
10. **Namespace objects** (US8): Namespace coverage rules, patch filter, 5 s cap.
11. **Hardening**: e2e, benchmark for SC-007, documentation notes listed below.

### Things user documentation must say

- Platform rules that must hold belong in validating webhooks, validating policies or Pod Security; team mutators run after platform mutators (spec assumption).
- Aggregated API servers are not covered (R2).
- Default-refused destination ranges, `internalCIDRs` for public pod or node ranges, and the egress-selector requirement in proxy-only environments (R9).
- The EndpointSlice residual risk for Service webhooks (R10).
- Publication should name vendor hosts, not team-controlled hosts (spec decision 3).

## Risks

| Risk | Mitigation |
|---|---|
| Gate on with the alpha API not served would stall requests waiting for informers | Plugins take an explicit enablement signal and stay inert (R7) |
| Refactor of cluster-level matching or patch code changes behaviour | Extraction only, existing unit and integration suites unchanged and passing; reviewed as separate commits |
| Destination policy too strict for real vendors behind private links | `allowedInternalDestinations`; documented |
| Destination policy too loose where pods or nodes use public ranges | Node informer check; `internalCIDRs`; documented |
| High-cardinality metric labels | Bounded by per-namespace limits; series deleted with the config; alpha stability |
| Status write volume | Coalescing and per-config rate limits (R15) |
| HA API servers briefly disagree after an operator file change | Same model as other file-based API server config; documented |
| Spec says 1.39, tree is 1.38 | R1, flagged for review |

## Complexity Tracking

No constitution or repository-rule violations to justify.
