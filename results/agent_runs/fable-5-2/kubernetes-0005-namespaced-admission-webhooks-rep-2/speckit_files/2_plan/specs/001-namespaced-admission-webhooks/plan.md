# Implementation Plan: Namespaced Admission Webhooks

**Branch**: `001-namespaced-admission-webhooks` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-namespaced-admission-webhooks/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add two namespaced alpha kinds, `NamespacedValidatingWebhookConfiguration` and `NamespacedMutatingWebhookConfiguration`, to `admissionregistration.k8s.io/v1alpha1`, and one new kube-apiserver admission plugin, `NamespacedAdmissionWebhook`, that calls their webhooks for requests in the namespaces they cover. Everything is behind the `NamespacedAdmissionWebhooks` feature gate (alpha, off).

The spec treats "platform guardrails unchanged" and "bounded blast radius" as hard constraints, so the technical approach is shaped by four choices (details in [research.md](./research.md)):

1. **The cluster-level webhook path is not modified.** The new plugin sits after `ValidatingAdmissionWebhook` in `AllOrderedPlugins`, has its own dispatchers, and reuses only side-effect-free exported helpers (`request`, `rules`, `object`, `matchconditions`). Cluster-level webhooks, admission policies and Pod Security therefore run for exactly the requests they run for today, on the same objects (FR-026, FR-029, SC-002).
2. **Namespaced webhooks are called through a separate, hardened HTTP client**, not `webhookutil.ClientManager`. It never consults the `AuthenticationInfoResolver` (which is where kubeconfig credentials and the loopback superuser config for `kubernetes.default.svc` come from), resolves names itself and checks the IP it is about to dial, restricts redirects, and attaches the bearer credential only for the configured host (FR-016–FR-019, FR-023).
3. **Write-time authority checks live in the registry layer**, next to the existing `validatingadmissionpolicy/authz.go` pattern, so they apply whenever the API is served, whether or not the gate or plugin is on. Checks that need the final, post-mutation object (team label assignment on Namespaces) live in the plugin's validating step.
4. **One shared in-process manager** (operator settings, coverage index, credential cache, client factory, status recorder) is built once in the control plane config and injected into the plugin, the REST storage and a status controller. Operator settings come from one file named by a new kube-apiserver flag.

Two supporting kinds are added beyond the two the spec names, because FR-025 and FR-015 cannot be met without somewhere to put the data: `WebhookCredentialGrant` (persisted, in the Secret's namespace) and `NamespacedWebhookCoverage` (read-only, computed, not persisted).

## Technical Context

**Language/Version**: Go 1.27 (per `go.mod`); tree is at Kubernetes `1.38` (`DefaultKubeBinaryVersion`)

**Primary Dependencies**: in-tree only — `k8s.io/apiserver` (admission framework, webhook `request`/`predicates`/`matchconditions` packages, CEL, audit, egress selector), `k8s.io/client-go` (informers, listers, `rest.UnversionedRESTClientForConfigAndClient`, `tools/events`), `k8s.io/component-base` (feature gates, metrics), `k8s.io/kubectl`. No new vendored modules.

**Storage**: etcd through the generic registry for the two config kinds and `WebhookCredentialGrant`; `NamespacedWebhookCoverage` is computed from informers and not stored. No storage migration (alpha).

**Testing**: `make test WHAT=...` unit tests next to the code; `make test-integration WHAT=./test/integration/apiserver/admissionwebhook` for end-to-end admission behaviour against a real apiserver + etcd; e2e under `test/e2e/apimachinery` tagged with the feature gate; `make verify` for generated code, API rules, feature-gate list and boilerplate.

**Target Platform**: `kube-apiserver` (Linux control plane) and `kubectl` (all client platforms)

**Project Type**: Kubernetes monorepo feature: API types in `staging/src/k8s.io/api`, server code in `pkg/` and `plugin/`, CLI in `staging/src/k8s.io/kubectl`

**Performance Goals**: namespace with no covering config: one lock-free map lookup, p99 added latency < 1 ms (SC-009). Status writes at most one per config per 30 s regardless of call volume (FR-003). Secret reads at most one per referenced Secret per 60 s per API server.

**Constraints**: 30 s per-phase budget for all namespaced webhooks on a request (FR-021); 5 s total for Namespace-object requests; per-webhook timeout 1–30 s; per-owning-namespace cap on in-flight calls; bearer values never logged, cached ≤ 60 s (spec allows ≤ 5 min); metric label sets fixed and tenant-independent (FR-036).

**Scale/Scope**: up to 10 configs × 10 webhooks per kind per namespace, 10 `Team` configs per kind per team value (all operator-configurable); index sized for tens of thousands of namespaces. Roughly: 4 API kinds, 1 admission plugin, 1 shared library package, 4 registry packages, 1 config kind + flag, 1 kubectl command, describers/printers, RBAC bootstrap rules.

**Unknowns resolved in research**: none left as NEEDS CLARIFICATION. Decisions made without anyone to ask are listed in [research.md](./research.md) §"Decisions taken unilaterally"; the ones most likely to be contested:

- The feature gate is registered at the tree's current version (1.38 today) rather than the PRD's 1.39, because a gate versioned ahead of the binary is `PreAlpha` and cannot be enabled, which would make the feature untestable. Bump to 1.39 if the tree has moved by merge time.
- `matchPolicy` is included on webhook entries although the spec's FR-001 list omits it.
- Aggregated API servers do not run the plugin (it would require giving them Secret read access); resources they serve are not covered in alpha.
- `HTTP(S)_PROXY` is not honoured for namespaced webhook calls in alpha, because the connect-time address check cannot be done through a forward proxy.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles. The gates below are taken from the repository's checked-in `AGENTS.md`, which is the only binding project guidance.

| Gate (source: `AGENTS.md`) | Pre-research | Post-design |
|---|---|---|
| Generated files are read-only; regenerate with `make update` | PASS — plan lists hand-written files only; generated outputs are a `make update` step | PASS |
| `go.mod`/`go.work`/vendor not edited by hand | PASS — no new dependencies | PASS |
| Staging is source of truth; staging never imports `k8s.io/kubernetes` | PASS — API types, config types and kubectl code are in staging and import only staging; the plugin and shared library are in `k8s.io/kubernetes` | PASS |
| Every `.go` file carries the boilerplate header | PASS — called out for tasks | PASS |
| Changes focused and reviewable | PASS with note — large feature; structured so it can land as a commit series (API → registry → library → plugin → kubectl), each buildable | PASS |
| Add relevant tests, no coverage-only tests | PASS — test plan is organised around spec scenarios and abuse cases | PASS |
| Packages lowercase, single word, match directory | PASS — `namespacedwebhook`, `coverage`, `destination`, `credentials`, `hookclient`, `status` | PASS |
| Error messages actionable and specific | PASS — error formats are part of the contract ([contracts/admission-behavior.md](./contracts/admission-behavior.md)) | PASS |
| Comments explain why | PASS — convention noted for implementation | PASS |

No violations. One deliberate cost is recorded under Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-namespaced-admission-webhooks/
├── plan.md              # This file
├── research.md          # Phase 0: decisions, rationale, alternatives
├── data-model.md        # Phase 1: kinds, fields, validation, derived state
├── quickstart.md        # Phase 1: how to run and validate the feature
├── contracts/
│   ├── api-resources.md           # the four kinds, RBAC, write-time rules
│   ├── admission-behavior.md      # dispatch order, exemptions, errors, audit, metrics, events
│   ├── operator-configuration.md  # feature gate, flag, config file kind
│   └── kubectl.md                 # kubectl admission pause, describe, get
└── tasks.md             # Phase 2 output (/speckit-tasks; not created here)
```

### Source Code (repository root)

Hand-written files. Generated code (`zz_generated.*`, `generated.pb.go`, `generated.proto`, swagger docs, OpenAPI, typed clients, informers, listers, apply configurations, API fixtures, feature-gate reference list) is produced by `make update` and never edited.

```text
staging/src/k8s.io/api/admissionregistration/v1alpha1/
├── types.go                      # + 4 kinds, list types, webhook/clientConfig/status structs
└── register.go                   # + known types

staging/src/k8s.io/apiserver/pkg/apis/apiserver/
├── types.go, v1alpha1/types.go   # + NamespacedAdmissionWebhookConfiguration (operator settings)
├── v1alpha1/defaults.go, register.go
└── validation/                   # + validation for the settings kind

staging/src/k8s.io/kubectl/pkg/
├── cmd/admission/                # new: admission.go, pause.go (+ tests)
├── cmd/cmd.go                    # register `kubectl admission`
└── describe/describe.go          # + describers for both config kinds, grant, coverage

pkg/apis/admissionregistration/
├── types.go, register.go         # internal types
├── v1alpha1/defaults.go          # scope, timeout=10, failurePolicy=Fail, matchPolicy, namespaces
├── validation/namespaced.go      # new: stateless validation (+ tests)
└── fuzzer/fuzzer.go

pkg/registry/admissionregistration/
├── namespacedvalidatingwebhookconfiguration/   # strategy.go, authz.go, storage/storage.go (+ /status)
├── namespacedmutatingwebhookconfiguration/     # same shape
├── webhookcredentialgrant/                     # strategy.go, storage/storage.go
├── namespacedwebhookcoverage/                  # storage.go: read-only Getter/Lister over the index
└── rest/storage_apiserver.go                   # register v1alpha1 resources; takes the manager

pkg/kubeapiserver/admission/namespacedwebhook/  # new shared library (no admission.Interface here)
├── manager.go        # Manager: settings + informers + the pieces below; Ready()
├── settings.go       # internal form of operator settings, defaults
├── coverage/         # namespace -> ordered hooks index; team/cap/exclusion rules
├── destination/      # address policy, checking dialer, redirect policy, service target checks
├── credentials/      # authSecretRef resolution, grant matching, TTL cache, redaction
├── hookclient/       # hardened REST client factory + bounded response excerpt
└── status/           # recorder (in-memory), rate-limited /status writer, event emitter

plugin/pkg/admission/namespacedwebhook/         # new admission plugin
├── admission.go      # Register, Admit, Validate, exemptions, readiness
├── accessor.go       # v1alpha1 webhook -> webhook.WebhookAccessor (no-authorizer matcher)
├── mutating.go       # sequential dispatcher, reinvocation, budget
├── validating.go     # parallel dispatcher, budget
├── namespaceobject.go# FR-028 allowlist filter for Namespace requests
├── teamlabel.go      # FR-014 authorization of team label changes
├── errors.go         # FR-032/FR-033 message construction
├── audit.go          # FR-031/FR-035 annotations
└── metrics.go        # FR-036 bounded-label metrics

pkg/kubeapiserver/options/
├── plugins.go                    # add plugin after ValidatingAdmissionWebhook; default on
└── namespacedwebhooks.go         # new: --namespaced-admission-webhook-config flag + loader

pkg/controlplane/
├── apiserver/config.go           # build Manager (egress dialers, service resolver, loopback client)
├── apiserver/admission/          # initializer: WantsNamespacedWebhookManager
├── instance.go                   # hand Manager to admissionregistration RESTStorageProvider
└── (post-start hook)             # start-namespaced-webhook-status-controller

pkg/features/kube_features.go                     # NamespacedAdmissionWebhooks gate
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/  # policy.go (+ testdata/*-featuregates.yaml)
pkg/printers/internalversion/printers.go          # table columns for the new kinds

test/integration/apiserver/admissionwebhook/      # namespaced_*_test.go, one file per story group
test/integration/etcd/data.go                     # storage fixtures for persisted kinds
test/e2e/apimachinery/namespaced_webhook.go       # gated e2e: Story 1 + Story 2 smoke
```

**Structure Decision**: Follow the existing split for admission features. API types go in `staging/src/k8s.io/api`; internal types, defaults and validation in `pkg/apis/admissionregistration`; REST storage in `pkg/registry/admissionregistration`. The plugin is a kube-apiserver plugin under `plugin/pkg/admission` rather than a generic one under `staging/src/k8s.io/apiserver`, because it needs Secret access, the kube feature gate and kube-apiserver wiring that aggregated servers should not get. Code shared between the plugin, the registry and the status controller sits in `pkg/kubeapiserver/admission/namespacedwebhook`, beside the existing `exclusion` package. Existing files under `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/{generic,mutating,validating}` and `pkg/util/webhook` are **not** changed.

### Build order

Each step compiles and passes its own tests; later steps depend on earlier ones.

1. Feature gate; API types (external + internal), defaults, stateless validation, fuzzer; `make update`.
2. Operator settings kind, flag, loader, validation, defaults.
3. Shared library: `coverage`, `destination`, `credentials`, `hookclient`, `status`, `Manager` (unit-tested in isolation with fake listers, fake clock, fake resolver/dialer).
4. Registry: storage, strategies, write-time authorization and stateful validation, `/status`, coverage resource; RBAC bootstrap rules; printers.
5. Plugin: exemptions, validating dispatch, mutating dispatch + reinvocation, Namespace-object filter, team-label authorization, errors/audit/metrics; registration and wiring; status controller post-start hook.
6. kubectl: `admission pause`, describers.
7. Integration and e2e tests per user story; quickstart walk-through.

### Requirement coverage

| Requirements | Where |
|---|---|
| FR-001, FR-002 (shape, limits), FR-004, FR-008 | `v1alpha1/types.go`, `pkg/apis/.../validation/namespaced.go`, defaults |
| FR-002 (per-namespace cap), FR-010 (no configs in excluded ns), FR-012, FR-016 (write), FR-024, FR-025 (write), FR-030 (write) | registry `strategy.go` / `authz.go` using `Manager` |
| FR-003, FR-034 | `status/` + post-start hook; `/status` REST |
| FR-005 | `kubectl/pkg/cmd/admission`, `describe.go`, printers |
| FR-006, FR-007 | `bootstrappolicy/policy.go`; no credentials anywhere in `hookclient` except `authSecretRef` |
| FR-009–FR-011, FR-013, FR-020 | `coverage/` + plugin exemptions |
| FR-014 | plugin `teamlabel.go` |
| FR-015 | `namespacedwebhookcoverage` REST + `view` rule |
| FR-016–FR-019 | `destination/`, `hookclient/` |
| FR-021 | plugin dispatchers (budget), `Manager` in-flight limiter, index fast path |
| FR-022 | `accessor.go` + existing `request.CreateV1AdmissionReview` |
| FR-023–FR-025 (call time) | `credentials/` |
| FR-026, FR-029 | plugin position in `plugins.go`; no edits to cluster-level path |
| FR-027, FR-028 | plugin `admission.go`, `namespaceobject.go` |
| FR-030 (enforcement), FR-031 | plugin pause filter, `audit.go`, `metrics.go` |
| FR-032, FR-033 | `errors.go`, `hookclient` excerpt + `credentials` redaction |
| FR-035, FR-036 | `audit.go`, `metrics.go` |
| FR-037, FR-038 | gate, `plugins.go`, settings kind + flag |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No gate is violated. One cost is recorded because a reviewer will ask about it.

| Item | Why Needed | Simpler Alternative Rejected Because |
|------|------------|-------------------------------------|
| New mutating/validating dispatchers instead of reusing `mutating.mutatingDispatcher` / `validating.validatingDispatcher` (about 500 lines that resemble existing code) | The existing dispatchers call `ClientManager` (credential-bearing), pass the authorizer to match conditions, emit metrics labelled by webhook name, treat Namespace objects like any other, and produce error text and audit keys in the cluster-level format. Each of those is something FR-004, FR-018, FR-028, FR-032–FR-036 require to differ. | Parameterising the existing dispatchers would put option-dependent branches in the hot path every cluster-level webhook call takes. A mistake there changes platform guardrail behaviour, which is the one thing FR-029/SC-002 say must not happen. Duplication confined to the new plugin is the smaller risk. |
| Two kinds beyond the spec's two (`WebhookCredentialGrant`, `NamespacedWebhookCoverage`) | FR-025 needs a grant object owned by the Secret's namespace; FR-015 needs a way for namespace members to see covering configs that live elsewhere. | Annotations on Secrets are unvalidated and writable by anyone who can edit the Secret. Writing coverage onto Namespace objects or into Events fights platform reconcilers or is lossy. |
